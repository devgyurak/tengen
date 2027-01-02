#!/usr/bin/env python3
"""The gate. The Stop hook, pre-commit, CI and people all run this file.

    python3 scripts/agentic/checks.py                     # everything
    python3 scripts/agentic/checks.py architecture docs   # some groups
    python3 scripts/agentic/checks.py --staged static     # what a commit would contain, and only groups it touches (pre-commit)

static        generated agents and skills, links, English, secrets, and the conventions of tests
architecture  which package may use what (architecture.py)
docs          documents changed together with the code they describe (doc_sync.py)
blood         compiler check, lint and tests
problems      every problem and lesson in content/ solved completely and compared with its file
selftest      tests of the hooks and of these checks
"""

import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import architecture
import doc_sync
from common import ROOT, SECRET, clean_env, files, glob_match, run, staged, staged_copy

# Which files each group depends on. The Stop hook reruns a group only when one of them changed.
GROUPS = {
    "static": ["**"],
    "architecture": ["**/*.blood", "docs/architecture.md", "scripts/agentic/architecture.py", "scripts/agentic/common.py"],
    "docs": ["**"],
    "blood": ["**/*.blood", "package.lock", "packages/**", "scripts/blood", "scripts/agentic/checks.py", "scripts/agentic/common.py"],
    "problems": ["content/**", "packages/core/**", "packages/solver/**", "workspace.blood", "scripts/problems", "scripts/agentic/checks.py"],
    "selftest": ["scripts/**", ".agents/**", ".claude/**", ".codex/**", ".opencode/**", ".grok/**", "opencode.jsonc", "workspace.blood",
                 "docs/architecture.md", "docs/doc-map.toml"],
}
# Tests that need an installed KataGo with its network. The gate leaves them out (docs/agentic-workflow.md#tests-with-katago).
LIVE_TAG = "live_katago"
LIVE_PACKAGES = ("packages/engine/", "packages/tengen/")  # Elsewhere the tag would only hide a test.

TEST = re.compile(r'(?<![\w.@])((?:@\w+(?:\([^)]*\))?\s*)*)(?<![\w.])test\s+"((?:[^"\\]|\\.)*)"\s*(?:\([^)]*\)\s*)?\{')
# Hangul, kana, Chinese characters and their punctuation.
CJK = re.compile(r"[\u1100-\u11ff\u2e80-\u9fff\ua960-\ua97f\uac00-\ud7ff\uf900-\ufaff\uff00-\uffef\U00020000-\U0003ffff]")
TEXTS = "packages/gui/src/text/"  # The words of the app, one file per language.


def find_tests(text):
    kinds = architecture.kinds(text)  # The brace must be code: a string may hold the text of a test.
    return [m for m in TEST.finditer(architecture.view(text, "cs")) if kinds[m.end() - 1] == "c"]


def lint_source(name, text):
    """The rules of .agents/rules/testing.md that a text search can decide."""
    is_test, code, comments = name.endswith("_tests.blood"), architecture.code_only(text), architecture.view(text, "/")
    problems = [f"{name}:{text.count(chr(10), 0, m.start()) + 1}: @skip hides a test; fix or delete it (.agents/rules/testing.md)"
                for m in re.finditer(r"@\s*skip\b", code)]
    tests = find_tests(text)
    for i, m in enumerate(tests):
        n = text.count("\n", 0, m.start(2)) + 1
        if not is_test:
            problems.append(f"{name}:{n}: tests live in *_tests.blood")
        if f'"{LIVE_TAG}"' in m.group(1) and not name.startswith(LIVE_PACKAGES):
            problems.append(f"{name}:{n}: {LIVE_TAG} takes a test out of the gate; only {' and '.join(LIVE_PACKAGES)} talk to KataGo")
        if not re.fullmatch(r"given .+, when .+, then .+", m.group(2)):
            problems.append(f'{name}:{n}: name the test "given ..., when ..., then ..."')
        body = comments[m.end():tests[i + 1].start() if i + 1 < len(tests) else len(text)]
        steps = [s for c in re.findall(r"^\s*// (Given|When / Then|When|Then)\b", body, re.M) for s in c.split(" / ")]
        if steps != ["Given", "When", "Then"]:
            problems.append(f"{name}:{n}: mark the parts // Given, // When, // Then once each, in that order (or // When / Then)")
    return problems


LINK = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^)\s]+))(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")


def prose(text):
    return re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)


def anchors(text):
    """The anchors GitHub gives to the headings of a document."""
    found, seen = set(), {}
    for heading in re.findall(r"^#{1,6}\s+(.+?)\s*#*$", prose(text), re.M):
        heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r"<!--.*?-->", "", heading)).strip().lower()
        slug = re.sub(r"[^\w\- ]", "", heading).replace(" ", "-")
        found.add(f"{slug}-{seen[slug]}" if slug in seen else slug)
        seen[slug] = seen.get(slug, 0) + 1
    return found


def check_links(root, names):
    problems = []
    for name in (n for n in names if n.endswith(".md") and not Path(root, n).is_symlink()):
        here = Path(root, name)
        for bracketed, plain in LINK.findall(re.sub(r"`[^`\n]*`", "", prose(here.read_text(encoding="utf-8")))):
            target = bracketed or plain
            path, _, anchor = target.partition("#")
            if re.match(r"[a-z]+:", target):
                continue
            there = here.parent / path if path else here
            if not there.exists() or (anchor and there.suffix == ".md" and anchor not in anchors(there.read_text(encoding="utf-8"))):
                problems.append(f"{name}: broken link {target}")
    return problems


def check_language(root, names):
    """Documents and comments are English. What users read is in TEXTS and in the problem data of content/, in four languages.
    Tests may hold samples in strings. A line with `lang-ok` may hold a name or a sample, but no text of the app."""
    problems = []
    for name in (n for n in names if not Path(root, n).is_symlink() and not n.startswith("content/")):
        try:
            text = Path(root, name).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if not CJK.search(text):
            continue
        blood = name.endswith(".blood")
        comments = architecture.view(text, "/") if blood else text
        code = architecture.view(text, "cs") if blood and not name.startswith(TEXTS) and not name.endswith("_tests.blood") else ""
        for n, line in enumerate(comments.split("\n"), 1):
            if CJK.search(line) and "lang-ok" not in line:
                problems.append(f"{name}:{n}: write this in English (.agents/rules/docs.md)")
        for n, line in enumerate(code.split("\n"), 1):
            if CJK.search(line):
                problems.append(f"{name}:{n}: text for users belongs to {TEXTS} (.agents/rules/languages.md)")
    return problems


def static(root=ROOT):
    names = files(root)
    problems = check_links(root, names) + check_language(root, names)
    problems += [f"{n} may hold secrets; add it to .gitignore" for n in names if SECRET.search(n)]
    for name in (n for n in names if n.endswith(".blood")):
        problems += lint_source(name, Path(root, name).read_text(encoding="utf-8"))
    code, out = run([sys.executable, Path(root, "scripts/agentic/gen_agents.py"), "--check"], cwd=root)
    return problems + ([out.strip()] if code else [])


def docs(root=ROOT):
    return doc_sync.check(root)


def blood_tests(root):
    """Fails when the compiler ran fewer tests than the files hold: `ok` must not mean "found nothing"."""
    texts = [Path(root, n).read_text(encoding="utf-8") for n in files(root) if n.endswith("_tests.blood")]
    expected = sum(f'"{LIVE_TAG}"' not in m.group(1) for text in texts for m in find_tests(text))
    if texts and not expected and not any(find_tests(text) for text in texts):
        return ["the *_tests.blood files hold no test that this check can read"]
    if not expected:  # No tests, or only live ones.
        return []
    code, out = run([Path(root, "scripts/blood"), "test", "--skip-tag", LIVE_TAG], cwd=root, timeout=400)
    if code:
        return [f"blood test:\n{tail(out)}"]
    passed = re.search(r"\bpassed=(\d+)", out)
    if not passed or int(passed.group(1)) != expected or not re.search(r"\bskipped=0\b", out):
        return [f"blood test: the files hold {expected} tests but the run reports otherwise. Is a file outside the package?\n{tail(out)}"]
    return []


def blood(root=ROOT):
    tool = Path(root, "scripts/blood")
    code, out = run([tool, "check"], cwd=root, timeout=150)  # With the tests below the time limit of the Stop hook.
    if code:
        return [f"blood check:\n{tail(out)}"]

    def lint(root):
        code, out = run([tool, "lint"], cwd=root, timeout=400)
        return [f"blood lint:\n{tail(out)}"] if code else []

    with ThreadPoolExecutor() as pool:
        return [p for r in pool.map(lambda f: f(root), (lint, blood_tests)) for p in r]


LEVELS = ("introductory", "elementary", "intermediate", "advanced")
# What a result of a user refers to. Hints, key points, source, review, and the subject and words of a lesson can change
# without another version.
WORDS = re.compile(r"(?:TGVE|TGHE|TGKE|TGSO|TGPE|TGRV|TGSU|TGNA|TGTX|TGAF)(?:\s*\[(?:\\.|[^\]\\])*\])+", re.S)


def value(key, text):
    return (re.findall(rf"(?<![A-Z]){key}\s*\[([^\]]*)\]", text) or [""])[0]


def committed(root=ROOT):
    """The problems and lessons in the last commit, and where the work began that is checked: in CI all of it is committed already."""
    commits, base = ["HEAD"], os.environ.get("TENGEN_BASE")
    if base:
        code, out = run(["git", "merge-base", base, "HEAD"], cwd=root)
        if code:
            raise SystemExit(f"TENGEN_BASE={base} is no commit of this history")
        commits.append(out.strip())
    found = []
    for commit in dict.fromkeys(commits):
        code, out = run(["git", "ls-tree", "-r", "--name-only", commit, "content/"], cwd=root)
        names = [] if code else [n for n in out.splitlines() if n.endswith(".sgf")]
        with ThreadPoolExecutor(8) as pool:
            found += [out for code, out in pool.map(lambda n, commit=commit: run(["git", "show", f"{commit}:{n}"], cwd=root), names) if not code]
    return found


def problems(root=ROOT, before=None):
    """`before` holds the earlier texts. Results refer to a problem by its TGID and to a lesson by its TGLE, so the name of the file may change."""
    earlier = {}
    key = lambda text: ("TGLE", value("TGLE", text)) if value("TGLE", text) else ("TGID", value("TGID", text))
    for old in committed(root) if before is None else before:
        earlier.setdefault(key(old), []).append(old)
    names = [n for n in files(root) if n.startswith(("content/problems/", "content/lessons/")) and n.endswith(".sgf")]
    lessons = [n for n in names if n.startswith("content/lessons/")]
    out, ids, seen, taught = [], {}, set(), set()
    for name in names:
        text = Path(root, name).read_text(encoding="utf-8")
        if key(text) in ids:
            out.append(f"{name}: {ids[key(text)]} has the same {key(text)[0]}")
        ids[key(text)] = name
        if name in lessons:
            taught.add(value("TGLV", text))
        else:
            seen.add((value("TGLV", text), value("TGGO", text)))
        bare = lambda text: re.sub(r"\s", "", WORDS.sub("", text))
        version = int(value("TGVE", text) or 0)
        for old in earlier.get(key(text), []):
            was = int(value("TGVE", old) or 0)
            if version < was:
                out.append(f"{name}: TGVE was {was} already and cannot go down")
            elif version == was and bare(old) != bare(text):
                out.append(f"{name}: position, moves or level changed, so TGVE has to go up (.agents/rules/problems.md)")
    out += [f"content/problems/: no problem to {goal} at the level {level}" for level in LEVELS for goal in ("live", "kill") if (level, goal) not in seen]
    out += [f"content/lessons/: no lesson at the level {level}" for level in LEVELS if level not in taught]
    for command, found in (("check", [n for n in names if n not in lessons]), ("lessons", lessons)):
        if found:
            code, text = run([Path(root, "scripts/problems"), command, *found], cwd=root, timeout=400)
            out += [f"scripts/problems {command}:\n{tail(text)}"] if code else []
    return out


def selftest(root=ROOT):
    problems = []
    tests = "scripts/agentic/tests/test_agentic.py"
    # One process per class: most of the time is waiting for git and the compiler.
    classes = re.findall(r"^class (\w+)\((?:unittest\.TestCase|\w*Project)\)", Path(root, tests).read_text(encoding="utf-8"), re.M)
    commands = [[sys.executable, tests, name] for name in classes if not name.endswith("Project")]
    if not commands:
        problems.append(f"{tests} holds no tests")
    commands.append(["node", "--test", "scripts/agentic/tests/plugin.test.mjs"])
    with ThreadPoolExecutor() as pool:
        for command, (code, out) in zip(commands, pool.map(lambda c: run(c, cwd=root, timeout=550, env=clean_env(TENGEN_SELFTEST="1", NO_COLOR="1", FORCE_COLOR="")), commands)):
            if code:
                problems.append(f"{' '.join(command[1:])}:\n{tail(out)}")
            elif re.search(r"\(.*skipped=\d", out):
                problems.append(f"{' '.join(command[1:])}: skipped tests prove nothing. Install the compiler with scripts/setup_blood.sh")
    return problems


def tail(text, limit=4000):
    text = text.strip()
    return text if len(text) <= limit else "...\n" + text[-limit:]


def left_out(root=ROOT):
    """How many tests only run with KataGo. The gate says so, because nobody else would notice."""
    return sum(f'"{LIVE_TAG}"' in m.group(1) for n in files(root) if n.endswith("_tests.blood") for m in find_tests(Path(root, n).read_text(encoding="utf-8")))


def skipped(name):
    """The self-tests run the Stop hook and this file, which must not run the self-tests again."""
    return name == "selftest" and bool(os.environ.get("TENGEN_SELFTEST"))


def run_groups(names, root=ROOT):
    """Problems per failing group. The groups share nothing, so they run side by side."""
    names = [n for n in names if not skipped(n)]

    def group(name):
        try:
            return architecture.check(root) if name == "architecture" else globals()[name](root)
        except Exception as e:  # An unreadable file is a failed check, not a crash that lets the work through.
            return [f"{type(e).__name__}: {e}"]

    with ThreadPoolExecutor() as pool:
        results = pool.map(group, names)
        return {n: r for n, r in zip(names, results) if r}


def main(names):
    only_staged = names[:1] == ["--staged"]
    names = names[only_staged:] or list(GROUPS)
    if any(n not in GROUPS for n in names):
        print(__doc__)
        return 2
    if only_staged:
        changed = staged()
        names = [g for g in names if any(glob_match(p, n) for p in GROUPS[g] for n in changed)]
        with staged_copy() as copy:
            failed = run_groups(names, copy)
    else:
        failed = run_groups(names)
    for name in names:
        print(f"{name}: {'FAILED' if name in failed else 'skipped (TENGEN_SELFTEST is set)' if skipped(name) else 'ok'}")
        if name == "blood" and (live := left_out()):
            print(f"  {live} tests need KataGo and did not run: scripts/blood test --tag {LIVE_TAG} --timeout=300")
        for problem in failed.get(name, []):
            print("  " + problem.replace("\n", "\n    "))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
