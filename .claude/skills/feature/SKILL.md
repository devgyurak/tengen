---
# Generated from .agents/skills/feature/SKILL.md by scripts/agentic/gen_agents.py. Do not edit.
name: feature
description: The full sequence for a feature, bug fix or refactoring in Tengen, from the spec to the report. Use for any change to packages/, content/ or scripts/.
---

# Feature

Do every step in the main session.

1. **Scope.** Find the phase and its criteria in `docs/spec.md`, and the open decisions in `docs/decisions.md`. Work of a later phase needs the user's agreement. State in two or three lines what will be true afterwards.
2. **Place.** Decide which package each part belongs to (`docs/architecture.md#packages`). What needs the host gets a service in `app` and an implementation in an adapter. A new package, dependency or capability is a decision: record it.
3. **Facts.** List the features of Blood and KataGo the change relies on. Confirm each one you have not already seen working in this repository (skill `blood`; for KataGo its documents and the installed version).
4. **Failing check.** Write the test and see it fail for the expected reason. For a bug, reproduce it first. For anything that waits for an answer, write the late and the stale answer first.
5. **Implement** the smallest change that passes. Use `scripts/blood check` and `scripts/blood test -k` while working.
6. **The game still works.** When `core`, `app`, `engine`, `gui` or `tengen` changed, check the 19×19 game against KataGo: the tests, and once it exists the running app without network. Say what you could not check.
7. **Languages.** A new or changed text exists in all four. Name translations that a reader of the language has not checked.
8. **Docs.** Update the documents that `doc_sync.py related <files>` names. Record decisions.
9. **Review** with the skill `adversarial-review`. Skip it only when no code, hook or check changed.
10. **Report** in the user's language: what changed, commands and results, decisions taken, what was not checked.
