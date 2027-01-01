---
paths:
  - "**/*_tests.blood"
---

# Tests

- Tests live next to the code in `*_tests.blood`. Name: `test "given <state>, when <action>, then <result>"`. Body: `// Given`, `// When`, `// Then` once each, or `// Given` and `// When / Then`.
- One behavior per test. No loops or branches, no sleeping, no `@skip`.
- Use cases run on fake services: an engine that answers late, twice, out of order, for an old position, or never. These cases come before the good one.
- Rules of Go: test the edge and corner, captures of several groups at once, snapback, ko and its end, repetition, and the count by both rule sets.
- Talking to KataGo is tested with recorded lines. Tests that start the real engine carry `@tag("live_katago")`; the gate leaves them out, so run them and report it when you changed `packages/engine/`.
- Texts: compare the typed result, not a sentence. Only tests of `packages/gui/src/text/` look at words.
- No test calls an LLM API, opens the real data folder or the keychain. Files go into a temporary folder.
- The gate compares the number of tests that ran with the number in the files.
