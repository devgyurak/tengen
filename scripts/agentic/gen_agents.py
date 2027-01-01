#!/usr/bin/env python3
"""Writes the subagents of each tool and Claude Code's copy of the skills from .agents/. `--check` only compares.

Each tool wants its own format for subagents, and Claude Code reads skills only from .claude/skills/.
"""

import json
import sys

from common import ROOT, frontmatter

NOTE = "Generated from {source} by scripts/agentic/gen_agents.py. Do not edit."
SKILLS = ROOT / ".claude/skills"


def render():
    out = {}
    for source in sorted((ROOT / ".agents/subagents").glob("*.md")):
        meta, body = frontmatter(source)
        name, description, note = meta["name"], json.dumps(meta["description"], ensure_ascii=False), NOTE.format(source=source.relative_to(ROOT))
        if "'''" in body:
            raise ValueError(f"{source}: ''' would end the TOML string")
        out[f".claude/agents/{name}.md"] = (
            f"---\n# {note}\nname: {name}\ndescription: {description}\ntools: Read, Grep, Glob, Bash\n---\n\n{body}")
        out[f".codex/agents/{name}.toml"] = (
            f"# {note}\nname = {json.dumps(name.replace('-', '_'))}\ndescription = {description}\n"
            f"developer_instructions = '''\n{body}'''\n")
        out[f".opencode/agents/{name}.md"] = (
            f"---\n# {note}\ndescription: {description}\nmode: subagent\npermissions:\n"
            + "".join(f'  - action: {a}\n    resource: "*"\n    effect: deny\n' for a in ("edit", "subagent"))
            + f"---\n\n{body}")
    for source in sorted(p for p in (ROOT / ".agents/skills").rglob("*") if p.is_file() and p.name != ".DS_Store"):
        text, name = source.read_text(encoding="utf-8"), source.relative_to(ROOT)
        if source.name == "SKILL.md":
            text = text.replace("---\n", f"---\n# {NOTE.format(source=name)}\n", 1)
        out[f".claude/{name.relative_to('.agents')}"] = text
    return out


def generated():
    folders = [ROOT / d / "agents" for d in (".claude", ".codex", ".opencode")] + [SKILLS]
    return {str(p.relative_to(ROOT)) for d in folders for p in d.rglob("*") if p.is_file() and p.name != ".DS_Store"}


def links(names):
    """Symbolic links at or above the generated files, such as the former .claude/skills. Writing through one would change a source."""
    paths = {p for n in names for p in (ROOT / n, *(ROOT / n).parents) if p.is_relative_to(ROOT) and len(p.relative_to(ROOT).parts) > 1}
    return [p for p in sorted(paths) if p.is_symlink()]


def main(check):
    want, problems, orphans = render(), [], False
    for path in links(want):
        if check:
            print(f"{path.relative_to(ROOT)} is a symbolic link. Run python3 scripts/agentic/gen_agents.py")
            return 1
        path.unlink()
    for name in sorted(generated() | set(want)):
        path = ROOT / name
        if name in want and path.is_file() and path.read_text(encoding="utf-8") == want[name]:
            continue
        problems.append(name)
        if check:
            continue
        if name not in want:
            print(f"{name}: has no source in .agents/; delete it or add one", file=sys.stderr)
            orphans = True
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(want[name], encoding="utf-8")
        print(f"wrote {name}")
    if check and problems:
        print("Out of date: " + ", ".join(problems) + ". Run python3 scripts/agentic/gen_agents.py")
        return 1
    return int(orphans)


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
