"""What the hook, the checks and the review script share. Standard library only, Python 3.11 or later."""

import hashlib
import json
import os
import re
import signal
import subprocess
import tempfile
from contextlib import contextmanager, suppress
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SECRET = re.compile(
    r"(?:^|/)(?:\.env(?:\.(?!example$|sample$|template$)[\w.-]+)?|\.netrc|\.pgpass|id_(?:rsa|ed25519|ecdsa)|[^/.][^/]*\.(?:pem|p8|p12|key))$"
    r"|(?:^|/)\.ssh/|(?:^|/)\.aws/credentials")
# Set for reviewer processes: they report, so the Stop gate must not send them back to work.
REVIEW = "TENGEN_REVIEW"


def clean_env(**extra):
    """The environment without GIT_DIR and the like, which git sets for its own hooks and which would redirect us.
    TENGEN_BASE names a commit of this repository, and what we start can work in another one."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "TENGEN_BASE"} | extra


def run(args, cwd=ROOT, timeout=600, stdin="", env=None, group=False):
    """Exit code and combined output. A missing program or a timeout is a failure, never an exception.
    With `group`, everything the program started ends with it, also when this script is interrupted."""
    try:
        p = subprocess.Popen([str(a) for a in args], cwd=cwd, stdin=subprocess.PIPE, text=True, errors="replace",
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env or clean_env(), start_new_session=group)
    except OSError as e:
        return 127, str(e)
    try:
        out = p.communicate(stdin, timeout=timeout)[0]
        return p.returncode, out
    except subprocess.TimeoutExpired:
        return 124, f"{args[0]} did not finish in {timeout} s"
    finally:
        if group:
            with suppress(ProcessLookupError, PermissionError):
                os.killpg(p.pid, signal.SIGKILL)
        elif p.poll() is None:
            p.kill()
        p.wait()


def git(*args, cwd=ROOT, **kw):
    code, out = run(["git", *args], cwd=cwd, **kw)
    if code:
        raise RuntimeError(f"git {' '.join(map(str, args))}: {out.strip()}")
    return out.strip()


def index_env():
    """`git commit -a` and `git commit <path>` use an index of their own and name it to the commit hooks in GIT_INDEX_FILE,
    which clean_env() removes for everything else."""
    index = os.environ.get("GIT_INDEX_FILE")
    return clean_env(GIT_INDEX_FILE=os.path.abspath(index)) if index else None


@contextmanager
def staged_copy(root=ROOT):
    """A repository with exactly the files of the next commit, so that no check looks at a file the commit leaves out."""
    with tempfile.TemporaryDirectory(prefix="tengen-staged-") as tmp:
        copy = Path(tmp).resolve() / "tengen"
        copy.mkdir()
        git("checkout-index", "-a", "-f", f"--prefix={copy}/", cwd=root, env=index_env())
        git("init", "-q", cwd=copy)
        git("add", "-A", "-f", cwd=copy)
        yield copy


def staged(root=ROOT, against=None):
    """The files that the next commit changes, deleted ones included."""
    out = git("diff", "--cached", "--name-only", "-z", "--no-renames", *([against] if against else []), cwd=root, env=index_env())
    return {n for n in out.split("\0") if n}


def state_dir(root=ROOT):
    path = Path(root, git("rev-parse", "--git-path", "agentic", cwd=root))
    path.mkdir(parents=True, exist_ok=True)
    return path


def files(root=ROOT):
    """Tracked and new files that git does not ignore, relative to root."""
    out = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", cwd=root)
    return sorted({f for f in out.split("\0") if f and (Path(root, f).is_file() or Path(root, f).is_symlink())})


def hashes(root=ROOT):
    result = {}
    for name in files(root):
        path = Path(root, name)
        data = os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
        result[name] = hashlib.sha256(data).hexdigest()[:16]
    return result


def glob_match(pattern, name):
    """`**/` spans folders, `*` stays inside one."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        else:
            out, i = out + ("[^/]*" if pattern[i] == "*" else re.escape(pattern[i])), i + 1
    return re.fullmatch(out, name) is not None


def frontmatter(path):
    """The `key: value` and `key:` + `  - item` subset of YAML that our own files use, and the body."""
    text = Path(path).read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n+", text, re.S)
    if not m:
        raise ValueError(f"{path}: no frontmatter")
    meta, key = {}, None
    for line in m.group(1).splitlines():
        if item := re.match(r"\s+- (.*)", line):
            meta[key].append(item.group(1).strip().strip('"'))
        elif pair := re.match(r"([\w-]+):\s*(.*)", line):
            key, value = pair.groups()
            meta[key] = value.strip().strip('"') if value.strip() else []
        else:
            raise ValueError(f"{path}: cannot read frontmatter line {line!r}")
    return meta, text[m.end():]


@contextmanager
def json_state(path):
    """A JSON object that parallel hook processes can update without losing each other's writes."""
    import fcntl
    with open(path, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            data = json.loads(f.read() or "{}")
        except ValueError:
            data = {}
        yield data
        f.seek(0)
        f.truncate()
        json.dump(data, f)
