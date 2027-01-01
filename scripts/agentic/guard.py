"""What an agent may not do in this repository. It catches accidents; it is not a security boundary.

`verdict(tool, name, input, cwd)` returns None or (decision, reason), where decision is "deny" or "ask".
"""

import fnmatch
import os
import re
import shlex
from pathlib import Path

from common import ROOT, SECRET

SHELLS = ("bash", "shell")
PREFIXES = {"sudo", "env", "command", "exec", "time", "timeout", "nohup", "nice", "xargs", "if", "while", "until", "then", "else", "do", "{", "!"}
SUBAGENTS = {"adversarial-reviewer"}
GENERATED = (".claude/agents/", ".claude/skills/", ".codex/agents/", ".opencode/agents/")
ASK_USER = " If it is needed, ask the user to run it."
BY_NAME = "{} ends every process of that name, also a KataGo or an app of the user. End the PID you started."
HOOKS = "Do not turn off the commit hooks. Fix what they report."


def verdict(tool, name, data, cwd=ROOT):
    kind = name.lower()
    if kind in SHELLS:
        reason = shell(data.get("command") or "", Path(cwd))
    elif kind in ("agent", "task", "subagent") or kind.endswith("spawn_agent"):  # Codex 0.173: collaborationspawn_agent
        return subagent(tool, data)
    elif kind in ("read", "grep"):
        reason = secret([str(data[k]) for k in ("file_path", "path", "glob", "include") if data.get(k)])
    else:
        reason = edit(edited_paths(name, data), Path(cwd))
    return ("deny", reason) if reason else None


def edited_paths(name, data):
    """The files an edit tool of any of the three CLIs touches."""
    kind = name.lower()
    if kind in ("apply_patch", "patch"):
        patch = data.get("command") or data.get("patchText") or data.get("input") or ""
        return re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", patch, re.M)
    if kind in ("edit", "write", "multiedit", "notebookedit"):
        return [p for p in [data.get("file_path") or data.get("path") or data.get("notebook_path")] if p]
    return []


def relative(path, cwd):
    """The path below the repository root, or None outside it."""
    full = os.path.normpath(os.path.join(cwd, os.path.expanduser(path)))
    for root in {str(ROOT), os.path.realpath(ROOT)}:
        if full == root or full.startswith(root + os.sep):
            return os.path.relpath(full, root)
    return None


def edit(paths, cwd):
    if reason := secret(paths):
        return reason
    for path in paths:
        name = relative(path, cwd) or ""
        if name.startswith(GENERATED):
            return f"{name} is generated. Edit its source in .agents/ and run python3 scripts/agentic/gen_agents.py."
        if name == "package.lock":
            return "package.lock is written by scripts/blood pkg lock."
        if name == ".git" or name.startswith(".git/"):
            return "Do not edit files in .git."
    return None


def may_be_secret(path):
    """Also a pattern such as `.env*`. A pattern that starts with a wildcard does not reach files with a leading dot."""
    name = re.sub(r"\{[^}]*\}", "*", os.path.basename(path))
    pattern = re.search(r"[*?\[]", name) and re.match(r"\.\w|id_", name)
    return SECRET.search(path) or (pattern and any(fnmatch.fnmatchcase(n, name) for n in (".env", ".env.local", ".netrc", ".pgpass", "id_rsa", "id_ed25519")))


def secret(paths):
    for path in paths:
        # --env-file=.env, file=@.env, HEAD:.env
        if any(may_be_secret(part) for part in [path, *re.split(r"[=@:,]", path)]):
            return f"{path} may hold secrets, so agents do not read or write it. Ask the user for the one value you need."
    return None


def subagent(tool, data):
    kind = str(data.get("subagent_type") or data.get("agent_type") or data.get("agent") or "").replace("_", "-")
    if kind in SUBAGENTS or os.environ.get("TENGEN_ALLOW_SUBAGENTS") == "1":
        return None
    # opencode asks through its own permissions in opencode.jsonc. Codex hooks cannot ask.
    decision = {"claude": "ask", "codex": "deny"}.get(tool)
    return decision and (decision, (
        f"Tengen uses a subagent only for adversarial review ({', '.join(sorted(SUBAGENTS))}), "
        f"not {kind or 'a general agent'}. Do this work in the main session."))


def without_documents(text):
    """Drops the bodies of here-documents."""
    return re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?^\s*\2\s*$", r"\3", text, flags=re.S | re.M)


def substitutions(text):
    """The commands in $(...) and backticks, also inside double quotes. The shell leaves single quotes alone."""
    text = re.sub(r""""(?:[^"\\]|\\.)*"|'[^']*'""", lambda m: "" if m.group(0)[0] == "'" else m.group(0), without_documents(text))
    return [a or b for a, b in re.findall(r"\$\(((?:[^()]|\([^()]*\))*)\)|`([^`]*)`", text)]


def commands(text):
    """Splits a shell line into simple commands. Quoted text stays one word, here-document bodies are dropped."""
    text = without_documents(text)
    text = text.replace("\\\n", " ").replace("\n", " ; ")
    text = re.sub(r"\$\(pwd\)|`pwd`|\$\{PWD\}|\$PWD\b", ".", text)
    try:
        lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>")
        lexer.whitespace_split, lexer.commenters = True, ""
        words = list(lexer)
    except ValueError:
        words = [w for w in re.split(r"\s+|([;&|()]+)", text) if w]
    current = []
    for word in words:
        if re.fullmatch(r"[;&|()]+", word):
            if current:
                yield current
            current = []
        else:
            current.append(word)
    if current:
        yield current


def without_patterns(words):
    """A search without what it searches for. The first plain word is the pattern, unless an option gives one."""
    start = 2 if words[0].endswith("git") else 1
    pattern = r"-[a-zA-Z]*e.*|--regexp(?:=.*)?"  # Also attached: -eKEY. An option that only contains an e counts too, which checks more words.
    given = any(re.fullmatch(pattern + r"|-[a-zA-Z]*f.*|--file(?:=.*)?", w) for w in words[start:])
    kept, before = words[:start], ""
    for word in words[start:]:
        if re.fullmatch(r"-[a-zA-Z]*e|--regexp", before):
            pass
        elif not given and not word.startswith("-") and not re.fullmatch(r"-[gABCmtTd]|--(?:glob|iglob|include|exclude|type)", before):
            given = True
        else:
            kept.append(word)
        before = word
    return kept


def without_text(words):
    """The words that can be files: not a commit message, what echo prints, or the pattern of a search."""
    program = os.path.basename(words[0]) if words else ""
    if program in ("echo", "printf"):
        return []  # Where it is written to is checked as an edit.
    if program in ("grep", "egrep", "fgrep", "rg") or (program == "git" and words[1:2] == ["grep"]):
        return without_patterns(words)
    if program == "git" and words[1:2] == ["log"]:
        return [w for before, w in zip(["", *words], words) if before not in ("-S", "-G", "--grep")]
    if program != "git" or "commit" not in words:
        return words
    return [w for before, w in zip(["", *words], words) if not re.fullmatch(r"-\w*m|--message", before) and not w.startswith("--message=")]


def shell(text, cwd, depth=0):
    for inner in substitutions(text) if depth < 3 else ():
        if reason := shell(inner, cwd, depth + 1):
            return reason
    if re.search(r"(?<![\w-])kill\s[^;&|\n]*(?:\$\(|`)\s*(?:pgrep|pidof)\b|(?<![\w-])(?:pgrep|pidof)\s[^;&\n]*\|\s*xargs\s(?:[^;&|\n]*\s)?kill\b",
                 re.sub(r"'[^']*'", "", without_documents(text))):
        return BY_NAME.format("kill with pgrep")
    for words in commands(text):
        if reason := secret(without_text(words)):
            return reason
        if reason := edit([to for sign, to in zip(words, words[1:]) if re.fullmatch(r"&?>{1,2}\|?", sign)], cwd):
            return reason
        env = []
        while words and (re.match(r"\w+=", words[0]) or words[0] in PREFIXES or (env and re.match(r"-|\d|\{\}$", words[0]))):
            env.append(words[0])
            words = words[1:]
        if not words:
            continue
        program, args = os.path.basename(words[0]), words[1:]
        if program in ("bash", "sh", "zsh") and depth < 3:
            for flag, script in zip(args, args[1:]):
                if re.fullmatch(r"-\w*c", flag) and (reason := shell(script, cwd, depth + 1)):
                    return reason
        elif re.fullmatch(r"python[\d.]*|node|bun|ruby|perl", program) and (reason := inline_program(args)):
            return reason
        elif program == "cd" and args:
            cwd = Path(os.path.normpath(os.path.join(cwd, os.path.expanduser(args[0]))))
        elif program == "rm" and (reason := remove(args, cwd)):
            return reason
        elif program in ("mv", "tee", "cp"):
            paths = [a for a in args if not a.startswith("-")]
            if reason := edit(paths if program == "mv" else paths[-1:], cwd):
                return reason
        elif (program == "pre-commit" and "uninstall" in args) or (program == "export" and any(a.startswith("SKIP=") for a in args)):
            return HOOKS
        elif program == "git" and (reason := git(args, env, cwd)):
            return reason
        elif program in ("pkill", "killall"):
            return BY_NAME.format(program)
        elif program == "security" and args and re.match(r"(?:find|dump|export)", args[0]):
            return "Do not read the keychain. It holds the API keys of the user."
    return None


def inline_program(args):
    """The quoted names in a program given on the command line: python3 -c "print(open('.env').read())"."""
    for flag, code in zip(args, args[1:]):
        if re.fullmatch(r"-\w*[cep]|--eval|--print", flag) and (reason := secret(re.findall(r"""['"]([^'"\s]+)['"]""", code))):
            return reason
    return None


def remove(args, cwd):
    for path in (a for a in args if not a.startswith("-")):
        if (relative(path, cwd) or "").startswith(".git/hooks"):
            return HOOKS
    if not any(a == "--recursive" or re.fullmatch(r"-\w*[rR]\w*", a) for a in args):
        return None
    for path in (a for a in args if not a.startswith("-")):
        path = re.sub(r"^\$\{?HOME\}?", "~", path)
        full = os.path.normpath(os.path.join(cwd, os.path.expanduser(re.sub(r"/?\*$", "", path) or ".")))
        root, below = str(ROOT), full.rstrip("/") + "/"
        if any((keep + "/").startswith(below) for keep in (root, str(Path.home()))) or (full + "/").startswith(root + "/.git/"):
            return f"rm -r {path} would delete the repository, its history, the home folder or a folder above them." + ASK_USER
    return None


def short_flags(args, takes_value=""):
    """Letters of clustered short options, up to one that takes a value: -anm x gives a, n, m."""
    letters = set()
    for arg in args:
        if re.match(r"-[A-Za-z]", arg):
            for letter in arg[1:]:
                letters.add(letter)
                if letter in takes_value:
                    break
    return letters


def git(args, env, cwd):
    while args and args[0].startswith("-"):
        if args[0] in ("-c", "--config-env") and len(args) > 1 and args[1].lower().startswith("core.hookspath"):
            return HOOKS
        if args[0] == "-C" and len(args) > 1:
            cwd = Path(os.path.normpath(os.path.join(cwd, os.path.expanduser(args[1]))))
        args = args[2:] if args[0] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env") else args[1:]
    if not args:
        return None
    sub, rest = args[0], args[1:]
    long = {a.split("=")[0] for a in rest if a.startswith("--")}
    if "--" in rest:
        long.add("--")
    short = short_flags(rest, "mFCctuS" if sub == "commit" else "")
    if (any(a.startswith("--no-v") and "--no-verify".startswith(a) for a in long) or (sub == "commit" and "n" in short) or any(e.startswith("SKIP=") for e in env)
            or (sub == "config" and any(a.lower() == "core.hookspath" for a in rest) and len(rest) > 1 and "--get" not in long)):
        return HOOKS
    destroys = {
        "push": long & {"--force", "--force-with-lease", "--mirror", "--delete", "--prune"} or short & set("fd")
                or any(a[:1] in "+:" for a in rest if a),
        "reset": long & {"--hard", "--merge"},
        "checkout-index": "f" in short or "--force" in long,
        "clean": ("f" in short or "--force" in long) and not ("n" in short or "--dry-run" in long),
        "checkout": long & {"--", "--force"} or short & set("fB") or (
            "b" not in short and any(Path(cwd, a).exists() for a in rest if not a.startswith("-"))),
        "restore": not ("--staged" in long or "S" in short) or "--worktree" in long or "W" in short,
        "switch": long & {"--force", "--discard-changes", "--force-create"} or short & set("fC"),
        "branch": short & set("DfMC") or "--force" in long or ("--delete" in long and "--force" in long),
        "stash": rest[:1] in (["drop"], ["clear"]),
        "worktree": rest[:1] == ["remove"] and ("--force" in long or "f" in short),
        "update-ref": "d" in short,
        "reflog": rest[:1] in (["expire"], ["delete"]),
        "filter-branch": True,
    }
    if destroys.get(sub):
        return f"git {sub} in this form can destroy work that cannot be recovered." + ASK_USER
    return None
