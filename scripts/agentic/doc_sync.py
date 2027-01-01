#!/usr/bin/env python3
"""Keeps documents and code together (docs/agentic-workflow.md#doc-sync).

1. docs/doc-map.toml says which document describes which files. Whoever changes the files changes the document too, or
   records why it stays true (`ack`, in a commit the trailer `Docs-Ack:`). A watched file without a rule is a violation.
2. Markers in documents are compared with the Blood source:
     <!-- sync: packages/core/src/board.blood::BOARD_SIZE -->19<!-- /sync -->   the literal value of a `const`
     <!-- sync: packages/core/src/board.blood::Board -->                        a definition with this name exists

    doc_sync.py related <file>...              the documents that describe these files
    doc_sync.py check                          uncommitted work, and the commits since develop or main (Stop hook)
    doc_sync.py check --staged <message file>  what is being committed (commit-msg hook)
    doc_sync.py check --range <base>           the commits since the branch left <base> (CI)
    doc_sync.py ack <doc> --reason "<why>"     the document is still true for the uncommitted work
"""

import hashlib
import re
import sys
import tomllib
from datetime import date
from pathlib import Path

import architecture
from common import ROOT, files, git, glob_match, json_state, run, staged, staged_copy, state_dir

BASES = ("origin/develop", "origin/main", "develop", "main")
MARKER = re.compile(r"<!--\s*sync:\s*(?P<path>[^\s:]+)::(?P<symbol>\w+)\s*-->(?:(?P<value>[^<]*)<!--\s*/sync\s*-->)?")
CLOSING = re.compile(r"<!--\s*/sync\s*-->")
TRAILER = re.compile(r"^Docs-Ack:\s*(\S+?):?\s+(\S.*)$", re.M)
DEFINITION = re.compile(r"^[ \t]*(?:(?:pub|priv|linear|shareable|extern)\s+)*(?:fn|struct|enum|service|layer|trait|const|bundle|type)\s+(?:\w+\.)*(\w+)", re.M)
CONSTANT = re.compile(r"^[ \t]*(?:(?:pub|priv)\s+)*const\s+(\w+)\s*(?::[^=\n]+)?=[ \t]*(.+)$", re.M)


# ---------------------------------------------------------------- the map

def load_map(root=ROOT):
    return tomllib.loads(Path(root, "docs/doc-map.toml").read_text(encoding="utf-8"))


def docs_for(data, name):
    return {d for rule in data.get("rule", []) if any(glob_match(p, name) for p in rule["code"]) for d in rule["docs"]}


def watched(data, name):
    return any(glob_match(p, name) for p in data.get("watched", []))


# ---------------------------------------------------------------- what changed

def split(text):
    return {n for n in text.split("\0") if n}


def has_head(root):
    return run(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=root)[0] == 0


def working_changes(root):
    if not has_head(root):
        return set(files(root))
    return split(git("diff", "--name-only", "-z", "--no-renames", "HEAD", cwd=root)) | split(git("ls-files", "-z", "--others", "--exclude-standard", cwd=root))


def fingerprint(root, names):
    h = hashlib.sha256()
    for name in sorted(names):
        path = Path(root, name)
        h.update(name.encode() + b"\0" + (hashlib.sha256(path.read_bytes()).digest() if path.is_file() else b"deleted"))
    return h.hexdigest()


# ---------------------------------------------------------------- part 1: changed together

def missing(data, changed, covered):
    """Problems of the changed files. `covered(doc, names)` tells whether the document was dealt with."""
    problems, by_doc = [], {}
    for name in sorted(n for n in changed if watched(data, n)):
        docs = docs_for(data, name)
        if not docs:
            problems.append(f"{name}: no rule in docs/doc-map.toml says which document describes it")
        for doc in docs:
            by_doc.setdefault(doc, []).append(name)
    return problems + [f"{doc} describes {', '.join(names)}" for doc, names in sorted(by_doc.items()) if not covered(doc, names)]


def check_working(root, data):
    changed = working_changes(root)
    with json_state(state_dir(root) / "doc-acks.json") as acks:
        known = dict(acks)
    return missing(data, changed, lambda doc, names: (doc in changed and Path(root, doc).is_file())
                   or known.get(doc, {}).get("files") == fingerprint(root, names))


def check_staged(root, message):
    """A merge answers only for what it changes beyond the two sides; their commits were checked before. For the same reason
    a document that came from one side says nothing about what the merge changes."""
    changed = staged(root)
    if run(["git", "rev-parse", "-q", "--verify", "MERGE_HEAD"], cwd=root)[0] == 0:
        code, out = run(["git", "merge-tree", "--write-tree", "--no-messages", "HEAD", "MERGE_HEAD"], cwd=root)
        if code not in (0, 1):  # 1 means conflicts, which then differ from the tree.
            raise RuntimeError(f"git merge-tree: {out.strip()}")
        changed = staged(root, against=out.split("\n")[0].strip())
    acks = dict(TRAILER.findall(git("interpret-trailers", "--parse", Path(message).resolve(), cwd=root)))
    with staged_copy(root) as copy:
        data = load_map(copy)
        found = missing(data, changed, lambda doc, names: (doc in changed and (copy / doc).is_file()) or doc in acks)
        return ([*found, ADVICE.strip()] if found else []) + verify(copy, data)


def check_range(root, data, base, also=frozenset()):
    """A document counts for the code of its own commit and of the commits before it, and so does a trailer.
    `also` holds documents that are being edited right now."""
    changed = split(git("diff", "--name-only", "-z", "--no-renames", f"{base}...HEAD", cwd=root))
    log = git("log", "-z", "--reverse", "--topo-order", "--no-renames", "--name-only", "--diff-merges=remerge",
              "--format=%x01%H %P%n%(trailers:key=Docs-Ack,unfold)%x02", f"{base}..HEAD", cwd=root)
    before, code, settled = {}, {}, {}
    for entry in log.split("\x01")[1:]:
        head, _, names = entry.partition("\x02")
        ids, _, trailers = head.partition("\n")
        commit, *parents = ids.split()
        before[commit] = {commit}.union(*(before.get(p, set()) for p in parents))
        for doc, _ in TRAILER.findall(trailers):
            settled.setdefault(doc, set()).update(before[commit])
        for name in {n.lstrip("\n") for n in names.split("\0")} & changed:
            settled.setdefault(name, set()).update(before[commit])
            if watched(data, name):
                for doc in docs_for(data, name):
                    code.setdefault(doc, set()).add(commit)
    return missing(data, changed, lambda doc, names: doc in also or code.get(doc, set()) <= settled.get(doc, set()))


def find_base(root):
    """The commit that the work on this branch is compared with. On the base itself, or without one, that is the commit before
    the last, because an empty range would pass whatever was committed there. None for the first commit, which adds everything."""
    def commit(name):
        return run(["git", "rev-parse", "-q", "--verify", f"{name}^{{commit}}"], cwd=root)[1].strip()

    base = next(filter(None, map(commit, BASES)), None)
    return base if base and base != commit("HEAD") else commit("HEAD^1") or None


def check_branch(root, data):
    base = find_base(root) if has_head(root) else None
    return check_range(root, data, base, also=working_changes(root)) if base else []


# ---------------------------------------------------------------- part 2: values and names

def literal(expression):
    """A Blood literal as a document writes it, or None for anything else."""
    if m := re.fullmatch(r'"((?:[^"\\]|\\.)*)"', expression):
        return m.group(1)
    if expression in ("true", "false"):
        return expression
    number = re.sub(r"_?(?:[iu](?:8|16|32|64|128)|f(?:16|32|64))$", "", expression) if not expression.startswith("0x") else expression
    number = number.replace("_", "")
    return number if re.fullmatch(r"-?(?:0x[0-9a-fA-F]+|\d+(?:\.\d+)?)", number) else None


def check_markers(root, name, document):
    problems, fenced = [], False
    for n, line in enumerate(document.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if fenced:
            continue
        line = re.sub(r"`[^`]*`", lambda m: "" if "<!--" in m.group() else m.group(), line)  # An example of the syntax.
        if CLOSING.search(MARKER.sub("", line)):
            problems.append(f"{name}:{n}: `/sync` without its marker on the same line, so nothing is compared")
        for m in MARKER.finditer(line):
            source = Path(root, m["path"])
            if not source.resolve().is_relative_to(Path(root).resolve()) or not source.is_file():
                problems.append(f"{name}:{n}: {m['path']} does not exist in this repository")
                continue
            text = source.read_text(encoding="utf-8")
            if m["symbol"] not in DEFINITION.findall(architecture.code_only(text)):
                problems.append(f"{name}:{n}: {m['path']} defines no {m['symbol']}. Renamed or deleted?")
            elif m["value"] is not None:
                value, shown = literal(dict(CONSTANT.findall(architecture.view(text, "cs"))).get(m["symbol"], "").strip()), m["value"].strip().strip("`")
                if value is None:
                    problems.append(f"{name}:{n}: {m['symbol']} is not a constant with a literal value, so it cannot be compared")
                elif shown != value and shown.replace(",", "") != value:
                    problems.append(f"{name}:{n}: the document says {shown}, the code {m['symbol']} = {value}")
    return problems


def verify(root, data):
    problems = [f"docs/doc-map.toml: {doc} does not exist" for doc in sorted({d for r in data.get("rule", []) for d in r["docs"]}) if not Path(root, doc).is_file()]
    for name in (n for n in files(root) if n.endswith(".md") and not Path(root, n).is_symlink()):
        problems += check_markers(root, name, Path(root, name).read_text(encoding="utf-8"))
    return problems


# ---------------------------------------------------------------- commands

ADVICE = """
Update the document so that it is true again. Only if nothing in it has changed:
  not committed yet: python3 scripts/agentic/doc_sync.py ack <doc> --reason "<why>", and the trailer below in the commit
  committed:         the trailer `Docs-Ack: <doc>: <why>` in the last paragraph of a commit message"""


def check(root=ROOT):
    """What the Stop hook asks: uncommitted work and the commits of this branch."""
    data = load_map(root)
    found = [*dict.fromkeys(check_working(root, data) + check_branch(root, data))]
    return ([*found, ADVICE.strip()] if found else []) + verify(root, data)


def ack(root, doc, reason):
    data = load_map(root)
    names = [n for n in working_changes(root) if watched(data, n) and doc in docs_for(data, n)]
    if not names or not reason.strip():
        print(f"{doc} describes none of the changed files" if not names else "Give a reason", file=sys.stderr)
        return 2
    with json_state(state_dir(root) / "doc-acks.json") as acks:
        acks[doc] = {"files": fingerprint(root, names), "reason": reason.strip(), "date": date.today().isoformat()}
    print(f"Recorded for {len(names)} files. It ends when one of them changes again.")
    return 0


def main(args):
    match args:
        case ["related", *names] if names:
            data = load_map()
            for name in names:
                print(f"{name}: {', '.join(sorted(docs_for(data, name))) or 'no document'}")
            return 0
        case ["ack", doc, "--reason", reason]:
            return ack(ROOT, doc, reason)
        case ["check"]:
            problems = check()
        case ["check", "--staged", message]:
            problems = check_staged(ROOT, message)
        case ["check", "--range", base]:
            data = load_map()
            found = check_range(ROOT, data, base)
            problems = ([*found, ADVICE.strip()] if found else []) + verify(ROOT, data)
        case _:
            print(__doc__)
            return 2
    print("\n".join(problems) or "Doc sync OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
