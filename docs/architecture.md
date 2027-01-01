# Architecture

Tengen is a native desktop app in Blood. This page says which part may use what, and which promises hold across parts. There is no product code yet: the packages below are the plan that the [architecture guard](#the-guard) enforces from the first file on. What the app does is in the [spec](spec.md).

## Packages

One workspace member per row. A folder appears with its first file.

| Folder | Package | Layer | Capabilities at most | Packages of Blood | Content |
| --- | --- | --- | --- | --- | --- |
| `packages/core/` | `tengen.core` | core | - | - | Go rules, board, captures, ko, scoring, move tree, SGF, problems with their difficulty, grading |
| `packages/app/` | `tengen.app` | app | - | - | Use cases: solve a problem, play a game, research branch, ask a question. Declares the services that adapters implement |
| `packages/engine/` | `tengen.engine` | adapter | `Clock`, `Env`, `Fs`, `Process` | - | KataGo as a child process, JSON over standard input and output |
| `packages/coach/` | `tengen.coach` | adapter | `Clock`, `Fs`, `Net`, `Process`, `Random`, `Scheduler` | `http` | The LLM API |
| `packages/store/` | `tengen.store` | adapter | `Clock`, `Env`, `Fs`, `Random`, `Stdio` | `sql`, `sql.sqlite` | Games and solving history in SQLite, problem files, API keys in the key store of the system |
| `packages/gui/` | `tengen.gui` | adapter | `Clock`, `Env`, `Fs`, `Process`, `Scheduler`, `Stdio` | `ui`, `ui.app`, `ui.tokens` | Windows, board, study panel |
| `packages/tengen/` | `tengen` | bin | `Clock`, `Env`, `Fs`, `Net`, `Process`, `Random`, `Scheduler`, `Stdio` | `ui`, `ui.app` | `main`: provides the adapters to the use cases |

Problem data is in `content/`, not in a package. It gets its format together with the first problem.

### Layers

`core` ← `app` ← `adapter` ← `bin`. A layer uses itself and what is left of it. Two exceptions make it stricter:

- Adapters do not know each other. The screen asks a use case, never KataGo or the LLM.
- `core` and `app`, their tests included, do not touch the host: no files, processes, network or environment. `app` may ask for `std.sys.Clock` and `std.sys.Random`, which tests can fix; not for `std.perf`, which reads the real clock, or `std.tasks`. Everything else is a service that `app` declares and an adapter implements.

### The guard

`python3 scripts/agentic/architecture.py` runs in the gate and after every edit of Blood code.

| Who | Refuses |
| --- | --- |
| The compiler | A reference to a package that `package.blood` does not list (`undeclared_dep`), also through another package. Providing a capability that `caps` does not name |
| The guard | A dependency, a capability or foreign code that the layer may not have. `caps` left out, because that allows everything. A namespace of another package, and `needs { std.sys.Fs }` in the inner layers, which the compiler both accepts. The same rules hold for `test_deps` and `test_caps`. A grant in `workspace.blood` that `GRANTS` in the script does not list. Files outside a package, and every field of a manifest it does not know, because some hide files (`unloaded`, `src`, `batches`). A difference between the table above and `PACKAGES` in the script |

A new package, dependency or capability needs four things in one change: its line in `PACKAGES`, the row above, a rule in `docs/doc-map.toml`, and the reason in [decisions](decisions.md).

The guard sees structure, not meaning. Whether a use case keeps the promises below is a matter of tests and of the adversarial review.

## Promises across parts

- **The 19×19 game against the local KataGo is always there.** It needs neither an API key nor the network, and it does not depend on `packages/coach/`. A change that breaks it is not finished.
- **The core decides what is legal.** A move from KataGo, the LLM, an SGF file or the user is played by `core` before anything shows it.
- **KataGo calculates, the LLM explains.** The LLM picks variations by ID and move number from an analysis. It never supplies moves, coordinates or numbers of its own.
- **Two lines of moves.** The main line changes only by a move that the user confirms, and by the answer of the opponent in a game. Questions and "play it out" work in a research branch. Going back restores turn and record.
- **Every request carries the ID of its position.** An answer for another position than the current one is dropped, whatever arrives first.
- **A local goal is graded locally.** Only reviewed variations grade a problem. The evaluation of the whole board never does.
- **No verdict without a result.** A timeout, a stopped engine or an unclear local result leaves the board as it is and records no failure.
- **Engine and core use the same rules.** Every query names rules and komi explicitly. Numbers keep their perspective (black or white) and are shown as estimates.

## Difficulty of problems

Each problem has exactly one level, given by the reviewer. The [spec](spec.md#levels-of-difficulty) proposes four; their number, names and criteria are [open](decisions.md#open-for-the-user), so confirm them with the user before `core` gets the type. The level is part of the problem data in `core`, a filter in the list, and a dimension of the statistics. It is never computed at run time.

## Languages

The app speaks English, Chinese, Korean and Japanese ([spec](spec.md#languages)).

- `core` and `app` hold no text for users. They return typed results and errors, and a screen turns them into words.
- The words are in `packages/gui/src/text/`, one file per language. Every text is a case of one closed type and each language matches all cases, so a missing translation does not compile.
- Goals and hints of problems are data in `content/`, in all four languages.
- `coach` gets the language with every question, and the glossary of Go terms for it.
- The gate refuses Hangul, kana and Chinese characters in Blood code outside `packages/gui/src/text/` and tests. English text written into a screen is not recognized; the review looks for it.

## Rules of the game

A game is played by Korean or Chinese rules ([spec](spec.md#korean-and-chinese-rules)). The rule set is a closed type in `core` and a value that the game, its SGF record, the position ID and every query to KataGo carry. Nothing assumes one of them.

| Differs by rule set | Korean | Chinese |
| --- | --- | --- |
| Counting in `core` | Territory and prisoners, so the record keeps the captures of both sides | Area |
| Rules sent to KataGo | `korean` | `chinese` or `chinese-ogs`, see [the open ko question](decisions.md#open-for-the-user) |
| Handicap | No bonus | KataGo adds one point per handicap stone for White (`whiteHandicapBonus`); `core` must count the same |
| A position that repeats in a long cycle | Simple ko allows it, so a game can end without a result | Depends on the same question |

Two analyses can be compared only when both used the same rule set. Research inside a problem always uses Chinese rules: a move in one's own territory then costs nothing, so playing out a refutation does not change the score.

## KataGo facts the code relies on

From the [analysis engine](https://github.com/lightvector/KataGo/blob/master/docs/Analysis_Engine.md) and [GTP extension](https://github.com/lightvector/KataGo/blob/master/docs/GTP_Extensions.md) documents, read on 2027-01-02. Confirm them with the installed version before building on them.

- One query or result per line. Results arrive in any order, so match them by `id`.
- `terminate` stops a query. It is answered at once, but a partial result of the stopped query can still follow.
- Values are from the perspective set by `reportAnalysisWinratesAs` in the config file. Set it, do not assume it.
- `chinese` means simple ko. `chinese-ogs` and `chinese-kgs` mean positional superko, with the same area scoring.
- `korean` means territory scoring with simple ko, and is the same as `japanese` for KataGo.
