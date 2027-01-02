---
paths:
  - "packages/engine/**"
  - "packages/coach/**"
  - "packages/store/**"
  - "packages/gui/**"
---

# Adapters

An adapter carries out requests of `packages/app/` and brings back events. It decides nothing about Go or learning.

## KataGo (`engine`)

- The 19×19 game must work with this adapter alone: no network, no API key.
- Treat the process as something that hangs, dies, or answers late and out of order. Every wait has a time limit and can be cancelled; a dead engine restarts from the current moves.
- Read standard output and standard error all the time. A full pipe stops the engine.
- Each query names board size, rules, komi and the number of visits. Moves that are compared get the same ones.
- End only the process you started, also when the app quits.

## LLM (`coach`)

- Send only the question, the position and the analysis. No names, events or comments from an SGF, no earlier conversation. The user sees what is sent before the first call.
- Send only fields that every service with the protocol of Chat Completions knows. A key goes to the origin it was typed for and nowhere else.
- The answer is untrusted input. It refers to variations by ID and move number; refuse what is not in the analysis.
- A failure here never stops a game or a problem.

## Data (`store`)

- API keys go into the key store of the system, never into SQLite, a file, a log or an error.
- A change of the schema has a migration and a test that opens the old version.

## Window (`gui`)

- Nothing slow on the thread of the window. Composing Korean, Japanese and Chinese text, moving the window and cancelling work while KataGo calculates.
- Test the mapping from pointer to point at the four corners and the centre, at several sizes and scale factors.
- State is never shown by colour alone.
- A new screen or control follows [how it looks](../../docs/architecture.md#how-it-looks). Look at it in both appearances, in English and at 960×640 before it is done.
