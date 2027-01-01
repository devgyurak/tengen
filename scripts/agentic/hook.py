#!/usr/bin/env python3
"""The one hook behind all three CLIs: hook.py <claude|codex|opencode> <start|guard|edit|stop>, JSON on stdin and stdout.

Claude Code and Codex call it directly and use the same JSON. For opencode, .opencode/plugins/tengen.js translates.
docs/agentic-workflow.md describes what each event does.
"""

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

BROKEN = None
try:
    import architecture
    import checks
    import doc_sync
    import guard
    from common import REVIEW, ROOT, frontmatter, git, glob_match, hashes, json_state, run, state_dir
except Exception as e:  # An agent may have broken one of these files. main() reports it like any other crash.
    BROKEN = e

SAME_FAILURE_LIMIT = 3
BLOCK_LIMIT = 8


def session_file(data):
    folder = state_dir() / "sessions"
    folder.mkdir(exist_ok=True)
    return folder / (re.sub(r"[^\w-]", "_", str(data.get("session_id") or "none"))[:100] + ".json")


def snapshot():
    """The state the groups of the gate depend on. Doc sync also looks at the commits, their base and the recorded acks."""
    acks = state_dir() / "doc-acks.json"
    return hashes() | {".git/HEAD": run(["git", "rev-parse", "-q", "--verify", "HEAD"])[1].strip(),
                       ".git/base": doc_sync.find_base(ROOT) or "",
                       ".git/agentic/doc-acks.json": hashlib.sha256(acks.read_bytes()).hexdigest() if acks.is_file() else ""}


def context(event, text):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}} if text else {}


def on_start(tool, data):
    path = session_file(data)
    for old in path.parent.glob("*.json"):
        if time.time() - old.stat().st_mtime > 14 * 86400:
            old.unlink(missing_ok=True)
    with json_state(path) as state:
        state["last"] = hashes()
        state.setdefault("baseline", snapshot())
        state["rules"] = []  # After a compaction the rules are no longer in the context.
    notes = []
    code, out = run([ROOT / "scripts/blood", "--toolchain-dir"])
    if code:
        notes.append(out.strip())
    if not os.environ.get(REVIEW) and not Path(ROOT, git("rev-parse", "--git-path", "hooks/pre-commit")).is_file():
        notes.append("The commit hooks are not installed. Tell the user to run: pre-commit install")
    return context("SessionStart", "\n".join(notes))


def on_guard(tool, data):
    found = guard.verdict(tool, data.get("tool_name") or "", data.get("tool_input") or {}, data.get("cwd") or ROOT)
    if not found:
        return {}
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": found[0], "permissionDecisionReason": found[1]}}


def on_edit(tool, data):
    """Says what applies to the files that just changed. A shell command does not name them, so compare all files."""
    cwd, tool_name = data.get("cwd") or ROOT, data.get("tool_name") or ""
    now = hashes()
    with json_state(session_file(data)) as state:
        last, state["last"] = state.get("last", now), now
    if tool_name.lower() in guard.SHELLS:
        names = [n for n in now if now[n] != last.get(n)]
    else:
        names = [n for p in guard.edited_paths(tool_name, data.get("tool_input") or {}) if (n := guard.relative(p, cwd))]
    if not names:
        return {}
    parts = []
    with json_state(session_file(data)) as state:
        seen = state.setdefault("rules", [])
        for rule in sorted((ROOT / ".agents/rules").glob("*.md")):
            meta, body = frontmatter(rule)
            if rule.name not in seen and any(glob_match(p, n) for p in meta["paths"] for n in names):
                seen.append(rule.name)
                parts.append(f"Rules for a file you changed (.agents/rules/{rule.name}):\n\n{body.strip()}")
    sources = [n for n in names if n.endswith(".blood")]
    problems = [p for n in sources if (ROOT / n).is_file()
                for p in checks.lint_source(n, (ROOT / n).read_text(encoding="utf-8"))]
    if sources:
        problems += architecture.check()
        code, out = run([ROOT / "scripts/blood", "--color", "never", "check"], timeout=50)
        if code:
            problems.append(f"scripts/blood check:\n{checks.tail(out)}")
    if problems:
        parts.append("Found after this change (ignore what your next edit resolves):\n" + "\n".join(problems))
    return context("PostToolUse", "\n\n".join(parts))


def on_stop(tool, data):
    """Lets the agent finish only when the groups its changes touch pass."""
    if os.environ.get(REVIEW) or data.get("agent_id"):
        return {}
    now = snapshot()
    passed_file = state_dir() / "passed.json"
    with json_state(session_file(data)) as state:
        baseline, released = state.get("baseline"), state.get("released", {})
    with json_state(passed_file) as passed:
        done = dict(passed)

    def fingerprint(tree, group):
        chosen = [(n, h) for n, h in sorted(tree.items()) if any(glob_match(p, n) for p in checks.GROUPS[group])]
        return hashlib.sha256(json.dumps(chosen).encode()).hexdigest()

    current = {g: fingerprint(now, g) for g in checks.GROUPS}
    todo = [g for g, f in current.items()
            if f not in (done.get(g), released.get(g), fingerprint(baseline, g) if baseline is not None else None)]
    failed = checks.run_groups(todo) if todo else {}
    with json_state(passed_file) as passed:
        passed.update({g: current[g] for g in todo if g not in failed})

    if failed:
        text = "\n\n".join(f"[{g}]\n" + "\n".join(p) for g, p in failed.items())
        digest = hashlib.sha256(re.sub(r"\d+", "", text).encode()).hexdigest()
        with json_state(session_file(data)) as state:
            state["same"] = state.get("same", 0) + 1 if state.get("digest") == digest else 1
            state["digest"], state["blocks"] = digest, state.get("blocks", 0) + 1
            last = state["same"] >= SAME_FAILURE_LIMIT or state["blocks"] >= BLOCK_LIMIT
            if last:
                state.update(released={g: current[g] for g in failed}, same=0, blocks=0)
        advice = ("This was the last automatic attempt, so the gate will not stop you again in this state. "
                  "Tell the user plainly which checks fail and why." if last else
                  "Fix the cause. If only the user can fix it, say so in your answer.")
        return {"decision": "block", "reason": f"The gate fails (python3 scripts/agentic/checks.py {' '.join(failed)}).\n\n{checks.tail(text, 8000)}\n\n{advice}"}

    with json_state(session_file(data)) as state:
        state.update(same=0, blocks=0)
    return {}


def main():
    tool, event = sys.argv[1:3]
    data = {}
    try:
        data = json.loads(sys.stdin.read() or "{}")
        if BROKEN:
            raise BROKEN
        result = {"start": on_start, "guard": on_guard, "edit": on_edit, "stop": on_stop}[event](tool, data)
    except Exception as e:  # A broken hook must be visible, but must not lock the user out of the session.
        message = f"scripts/agentic/hook.py {event} failed: {type(e).__name__}: {e}"
        result = {"systemMessage": message}
        if event == "stop" and not data.get("stop_hook_active"):
            result = {"decision": "block", "reason": f"{message}\nThe gate did not run. Run python3 scripts/agentic/checks.py and tell the user about this error."}
    if result:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
