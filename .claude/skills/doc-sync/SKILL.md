---
# Generated from .agents/skills/doc-sync/SKILL.md by scripts/agentic/gen_agents.py. Do not edit.
name: doc-sync
description: Brings documents back in line with the code. Use when the gate or a commit reports the group docs, when a package is added, or when a document states a number or name from the code.
---

# Doc sync

The gate fails when a file changed and the document that describes it did not, when a watched file has no rule in `docs/doc-map.toml`, and when a sync marker differs from the code.

1. `python3 scripts/agentic/doc_sync.py check` shows what is open, `related <file>` which documents describe a file.
2. Read the whole section that describes the change, not only the line that looks wrong. Correct what is no longer true, remove what no longer exists, and add what a reader would now miss.
3. Nothing to correct? Then say why: `python3 scripts/agentic/doc_sync.py ack <doc> --reason "<why it is still true>"`. It ends when the files change again. "Small change" is not a reason.
4. In the commit, the same reason is a trailer in the last paragraph: `Docs-Ack: <doc>: <reason>`. A document or trailer counts for its own commit and the ones before it, not for later code.

## Markers

```markdown
The board has <!-- sync: packages/core/src/board.blood::BOARD_SIZE -->19<!-- /sync --> lines.
<!-- sync: packages/core/src/board.blood::Board -->
```

The first compares the literal value of a `const`, the second only asks that the name exists. Use the first for limits and defaults that a reader relies on. Opening, value and closing stand on one line.

## A new package

In one change: the line in `PACKAGES` (`scripts/agentic/architecture.py`), the row in `docs/architecture.md`, the rule in `docs/doc-map.toml`, and the reason in `docs/decisions.md`. When the section of a package outgrows `docs/architecture.md`, move it to `docs/design/<package>.md` and point its rule there.
