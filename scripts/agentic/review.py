#!/usr/bin/env python3
"""Has another CLI review the current work in a throwaway copy, so the reviewer cannot touch the working tree.

    python3 scripts/agentic/review.py codex               # uncommitted work
    python3 scripts/agentic/review.py claude origin/develop  # everything since the branch left origin/develop

codex, claude, opencode or grok. When codex gives no review, for whatever reason, grok takes over.
The reviewer gets the diff range and .agents/subagents/adversarial-reviewer.md, nothing about the author's intent.
The report goes to stdout and .git/agentic/reviews/. Exit 0 means a review with a verdict, whatever the verdict.
"""

import json
import re
import shutil
import signal
import sys
import tempfile
import time
from pathlib import Path

from common import REVIEW, ROOT, SECRET, clean_env, files, frontmatter, git, run, state_dir

TIMEOUT = 1500
VERDICT = re.compile(r"^### Verdict: (?:BLOCK|FIX-THEN-SHIP|SHIP)\s*$", re.M)
CLAUDE_SETTINGS = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False}}


def snapshot(base):
    """Commits the working tree, new files included, without moving HEAD or the index. Returns (base, commit)."""
    identity = {f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER")
                for what, value in (("NAME", "tengen-review"), ("EMAIL", "review@localhost"))}
    has_head = run(["git", "rev-parse", "-q", "--verify", "HEAD"])[0] == 0
    with tempfile.TemporaryDirectory(prefix="tengen-index-") as tmp:
        env = clean_env(GIT_INDEX_FILE=f"{tmp}/index", **identity)
        empty = git("commit-tree", git("write-tree", env=env), "-m", "empty", env=env)
        if has_head:
            git("read-tree", "HEAD", env=env)
        git("add", "-A", env=env)
        start = git("merge-base", base, "HEAD") if base else git("rev-parse", "HEAD") if has_head else empty
        parents = ["-p", "HEAD"] if has_head else ["-p", empty]
        return start, git("commit-tree", git("write-tree", env=env), *parents, "-m", "work under review", env=env)


def command(tool, report, prompt):
    if tool == "claude":
        return ["claude", "-p", "--no-session-persistence", "--strict-mcp-config", "--setting-sources", "project",
                "--settings", json.dumps(CLAUDE_SETTINGS), "--permission-mode", "dontAsk",
                "--tools", "Read,Grep,Glob,Bash", "--allowedTools", "Read,Grep,Glob,Bash"]
    if tool == "codex":
        return ["codex", "exec", "--sandbox", "workspace-write", "--ephemeral", "-o", report, "-"]
    if tool == "grok":  # The profile is in .grok/sandbox.toml. Grok refuses to start when it cannot apply it.
        return ["grok", "--prompt-file", prompt, "--sandbox", "tengen-review", "--always-approve", "--disable-web-search",
                "--no-memory", "--no-subagents", "--output-format", "plain"]
    return ["opencode", "run", "--standalone"]


def review(tool, base, commit):
    """Runs one reviewer in a fresh copy. Returns the report, or None when there is no review."""
    if not shutil.which(tool):
        print(f"{tool} is not installed", file=sys.stderr)
        return None
    with tempfile.TemporaryDirectory(prefix="tengen-review-") as tmp:
        folder = Path(tmp).resolve()
        copy, report, prompt_file = folder / "tengen", folder / "report.md", folder / "prompt.md"
        git("clone", "-q", "--shared", "--no-checkout", ROOT, copy)
        git("checkout", "-q", "--detach", commit, cwd=copy)
        _, prompt = frontmatter(ROOT / ".agents/subagents/adversarial-reviewer.md")
        prompt += (f"\n## This review\n\nThe change is `git diff {base} {commit}`. You are in a disposable copy of the repository, "
                   "so experiments may modify it. Wait for every command you start, and write the report once, at the very end.\n")
        prompt_file.write_text(prompt, encoding="utf-8")
        code, out = run(command(tool, report, prompt_file), cwd=copy, stdin=prompt, timeout=TIMEOUT, env=clean_env(**{REVIEW: "1"}), group=True)
        text = report.read_text(encoding="utf-8") if report.is_file() and report.stat().st_size else out
    # Some tools print the whole session. The report is what follows the last verdict line.
    verdicts = list(VERDICT.finditer(text))
    if verdicts:
        text = text[verdicts[-1].start():]
    reports = state_dir() / "reviews"
    reports.mkdir(exist_ok=True)
    saved = reports / f"{time.strftime('%Y%m%d-%H%M%S')}-{tool}.md"
    saved.write_text(text, encoding="utf-8")
    if code or not verdicts:
        print(f"{text.strip()[-1500:]}\n\nNo verdict: this does not count as a review ({tool} exit {code}). Output: {saved}", file=sys.stderr)
        return None
    return f"{text.strip()}\n\n(reviewer: {tool}, saved: {saved})"


def main(args):
    if not args or args[0] not in ("claude", "codex", "opencode", "grok") or len(args) > 2:
        print(__doc__)
        return 2
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # So that the reviewer and the copy do not stay behind.
    if secrets := [n for n in files() if SECRET.search(n)]:
        print(f"These files may hold secrets and would be copied for the reviewer. Ignore or move them: {', '.join(secrets)}", file=sys.stderr)
        return 2
    base, commit = snapshot(args[1] if len(args) == 2 else None)
    if not git("diff", "--name-only", base, commit):
        print("Nothing to review. Pass a base, for example origin/develop.", file=sys.stderr)
        return 2
    report = review(args[0], base, commit)
    if report is None and args[0] == "codex":
        print("codex gave no review. Reviewing with grok.", file=sys.stderr)
        report = review("grok", base, commit)
    if report is None:
        print("Report that this review could not be done.", file=sys.stderr)
        return 1
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
