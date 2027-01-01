---
paths:
  - "**/*.blood"
---

# Blood code

- Establish every construct you are not sure of with the skill `blood`. Do not fill gaps with Rust, Go or TypeScript habits: `.` not `::`, `let` is mutable, comments are only `//` and `///`. There are no imports and no type aliases; another namespace is written out in full.
- A file is in `packages/<part>/src/` and its namespace is that of its package. A folder does not create a namespace.
- `package.blood` names every direct dependency and always has `caps`, `[]` for none. Ask for the least. The architecture guard knows the most a package may have.
- Side effects are requests that `packages/app/` returns as values and an adapter carries out. Only `main` and tests `provide` a layer of the host.
- Errors are types in `fails { ... }`. Do not turn a failure into an empty value.
- No text for users in code: return a typed result; the words are in `packages/gui/src/text/` (`.agents/rules/languages.md`).
- There is no formatter. Match the surrounding code: 4 spaces, trailing commas in multi-line lists.
- `scripts/blood pkg lock` writes `package.lock`. The compiler version is in `workspace.blood` only (skill `blood-upgrade`).
