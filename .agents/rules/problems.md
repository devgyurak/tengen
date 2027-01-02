---
paths:
  - "content/**"
---

# Problem data

- Required for each problem: ID, version, source, permission to use it, start position as SGF, turn, target stones, goal, accepted results, reviewed variations with refutations, hints for the three steps, difficulty. Goal and hints in all four languages.
- You may prepare a problem. Reviewed variations and the difficulty are confirmed by a human; mark what is not confirmed, and do not ship it.
- Do not copy problems from books, sites or other apps. Without a documented right to distribute it, a problem stays out. Old classics only as `docs/problems.md#classics` describes.
- A difficulty level follows the criteria in the spec. Each level has problems to live and problems to kill.
- Leave out what depends on ko, seki or outside stones while only plain results are graded.
- Lessons (`content/lessons/`): what a page claims about stones goes into `TGCL` or `TGNO`, so that it is checked. Nothing compares the words with it, so read them again yourself. Work out the moves of an exercise with `scripts/problems trees`, never by hand.
- Any change of position, variations or difficulty raises the version, because old results refer to it.
