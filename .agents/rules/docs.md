---
paths:
  - "**/*.md"
---

# Docs

- English, short sentences, conclusion first, no emoji. Say each thing in one place and link to it.
- Everything is English, comments too. `checks.py static` rejects Hangul, kana and Chinese characters. Exceptions: texts of the app (`.agents/rules/languages.md`) and lines with `lang-ok`, for a name or a sample. In Blood code `lang-ok` covers only the comment itself, never a string.
- `docs/spec.md` belongs to the user. Change it only when the user changed or approved the content, and raise its version.
- `docs/doc-map.toml` says which document describes which files; the gate fails when only the files changed (skill `doc-sync`).
- Put a number or name from the code between sync markers, so that the gate compares it.
- `docs/decisions.md` gets a row for every decision that the spec does not make. Do not settle an open decision silently.
