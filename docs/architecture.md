# Architecture

Tengen is a native desktop app in Blood. This page says which part may use what, and which promises hold across parts. The [architecture guard](#the-guard) enforces the table below. What the app does is in the [spec](spec.md).

## Packages

One workspace member per row. A folder appears with its first file.

| Folder | Package | Layer | Capabilities at most | Packages of Blood | Content |
| --- | --- | --- | --- | --- | --- |
| `packages/core/` | `tengen.core` | core | - | - | Go rules, board, captures, ko, scoring, move tree, SGF, problems with their difficulty, grading |
| `packages/app/` | `tengen.app` | app | - | - | Use cases: solve a problem, play a game, research branch, ask a question. Takes actions and events, returns requests for the adapters |
| `packages/engine/` | `tengen.engine` | adapter | `Clock`, `Env`, `Fs`, `Process` | - | KataGo as a child process, JSON over standard input and output |
| `packages/coach/` | `tengen.coach` | adapter | `Clock`, `Env`, `Fs`, `Process` | - | The LLM API, through the `curl` of the system |
| `packages/store/` | `tengen.store` | adapter | `Clock`, `Env`, `Fs`, `Random`, `Stdio` | `sql`, `sql.sqlite`, `ui.desktop` | Games and solving history in SQLite, problem files, the API key in the keychain, file dialogs |
| `packages/gui/` | `tengen.gui` | adapter | `Clock`, `Env`, `Fs`, `Process`, `Scheduler`, `Stdio` | `ui`, `ui.app`, `ui.tokens` | Windows, board, study panel |
| `packages/tengen/` | `tengen` | bin | `Clock`, `Env`, `Fs`, `Process`, `Random`, `Scheduler`, `Stdio` | `sql`, `sql.sqlite`, `ui`, `ui.app`, `ui.desktop` | `main`: provides the adapters to the use cases |

Problem data is in `content/`, not in a package.

### Layers

`core` ← `app` ← `adapter` ← `bin`. A layer uses itself and what is left of it. Two exceptions make it stricter:

- Adapters do not know each other. The screen asks a use case, never KataGo or the LLM.
- `core` and `app`, their tests included, do not touch the host: no files, processes, network or environment. `app` may ask for `std.sys.Clock` and `std.sys.Random`, which tests can fix; not for `std.perf`, which reads the real clock, or `std.tasks`. Everything else is a request that `app` returns as a value, and an event that comes back.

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

## The core

| File in `packages/core/src/` | What it knows |
| --- | --- |
| `point`, `board` | Points, groups, liberties, captures. The board is always 19×19 |
| `position` | What may be played: turn, ko, repetition, by the rules of the game. It keeps all earlier positions for that |
| `score` | Counting by area and territory. Dead stones and points inside a seki come from the players; `likely_seki` only guesses |
| `sgf` | The file as it is, in bytes. Nothing it does not understand is lost. A file in Shift_JIS, GBK or Big5 must name its encoding, because their second bytes can look like a bracket. Of a file with several games only the first is read |
| `line` | `MainLine` and `Branch` are two types, so code for explanations cannot change a game. `PositionId` names a position in a request and its answer |
| `record` | A game: an SGF with rules, komi, moves, result and bookmarks. Rules that it does not name are for the user to choose |
| `problem` | A problem, its reviewed tree, and attempts at it. A move outside the tree gets no verdict |

## The use cases

`State` holds everything the app knows. It changes only by `act` (what the user does) and `hear` (what an adapter reports), and both return requests. Time is an event too, `Tick`, so tests decide how late it is.

| File in `packages/app/src/` | What it holds |
| --- | --- |
| `messages` | Actions, events, requests |
| `state` | The state, and the position on the board: a problem or a game, with at most one research branch on top |
| `update` | The use cases |
| `study` | A question with its evidence, and the check of an explanation |
| `history` | Results of problems: what is due again, and the number that shows learning |

- **What KataGo calculates is derived, not commanded.** After every change `reconcile` lists what the state needs: the next move of the game, an estimate of dead stones, an answer in the branch, evidence for a question. Requests that are no longer needed are stopped, missing ones are sent. An answer counts only while its request is waiting, so late and double ones fall away in one place.
- **The game waits** while a branch is open or a question is being calculated.
- **A question is fixed to its position** when it is asked. Evidence comes from the reviewed tree when it knows the move, without KataGo; otherwise from KataGo. One search of the position finds the best move; then the position after the asked move and the one after the best move get the same search, because estimates from searches of different size cannot be compared.
- **In a problem that is open nothing is given away.** A question without a point asks for one instead of showing the best move, and the best alternative is not calculated.
- **Explanations name moves by marker.** The LLM writes `{A2}` for the second move of variation A; `checked_text` puts in the point. A sentence is left out when it has any other number, in digits or in words, an unknown marker, or a technique such as a ladder that `techniques_in` did not find in the evidence, or when it says that stones live or die: nothing could check that it agrees with the reviewed tree, so the screen shows the result from the tree itself. The list of words cannot be complete, which is why the LLM is also told not to write such sentences. Recognizing words needs the language, so the screen passes a function for it from `packages/gui/src/text/`.
- **The engine is started again by itself** up to three times without an answer in between; then the user decides. When two answers in a row did not come in time, "try again" starts another one.
- **Counting:** KataGo proposes whole chains as dead. The first click of the user marks all stones that usually die together, a click on a marked one gives back its chain. The guess at a seki follows the dead stones, except where the user has set it.

## The engine

`packages/engine/` runs KataGo as a child process and translates between its JSON lines and the requests and events of `app`. The main loop calls `Engine.poll` again and again; no call waits.

- All settings are arguments (`OPTIONS` in `engine.blood`), with `/dev/null` as the configuration file. KataGo writes no file.
- It counts as started when it answers `query_version`, which it does after loading the network. That took 12 to 41 seconds.
- It counts as dead when it ends, when it has not started after three minutes, or when it does not confirm one of the stopped questions within 20 seconds. Then it is ended and `EngineStopped` goes to `app`, which decides about a new start. How long an answer may take is the business of `app`.
- It ends with the app. If the app is killed, its input closes, and KataGo ends by itself.
- Tests with the tag `live_katago` play a whole game by each rule set with the use cases and the real KataGo, and compare the count with KataGo's estimate.

## The store

`packages/store/` keeps what stays when the app is closed. `carry_out` takes the requests of `app` and returns the event, if there is one.

- Games, results and settings are in one SQLite file. Each game is saved after every move, as SGF with a few columns for the list.
- The schema is a list of migrations. A new version is added at the end and tested with a database of the version before. A file of a newer app is refused, not changed; the app then runs without saving and says so.
- The API key is in the keychain of macOS only. It is read for a request to the LLM and never kept in the state, which knows only whether there is one.
- Problems are files `content/problems/*.sgf`. One that `core` refuses is skipped and named in the log; the content test fails for it, so a release cannot contain one.
- Files of the user are read up to 2 MB, and only when the user picks them in the dialog of the system.

## The window

`packages/gui/` draws the state and turns input into actions. It never changes the state: `draw` reads it, and `Ui.on` returns the action that the main loop gives to `app`.

| File in `packages/gui/src/` | What it holds |
| --- | --- |
| `window` | Messages, what only the window knows (typed text, forms, a question like "really resign?"), the frame around a screen |
| `board` | The board: points to places and back (`Grid`), and everything marked on it (`marks`) |
| `panel` | The panel beside the board: task, hints, result, count, questions and their answers |
| `pages` | Problems, new game, game records, settings |
| `look` | Colors, fonts, buttons. Each language has its own font, because one Chinese character looks different in Chinese and Japanese |
| `text/` | The words in four languages, the glossary for the coach, and `claims_in` |

- **`marks` is one function from the state to what is drawn**, so tests compare values, not pictures.
- **`claims_in` finds what a sentence of the LLM claims**: numbers in words, life and death, techniques. It searches for the words of all four languages whatever the language of the app, because an LLM can slip into another one. When in doubt it finds a claim, and the sentence is left out.
- The typed API key is drawn in the color of the field, with the number of characters beside it, and is forgotten when it is saved. `ui` has no field for secrets yet.
- There is one theme, a light one.

## Difficulty of problems

Each problem has exactly one level, given by the reviewer. The [spec](spec.md#levels-of-difficulty) defines the four. The level is part of the problem data in `core`, a filter in the list, and a dimension of the statistics. It is never computed at run time.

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
| Rules sent to KataGo | `korean` | `chinese-ogs` |
| Ko | Simple ko | Positional superko |
| Handicap | No bonus | One point per handicap stone for White. `core` counts them, and the query has them in its komi with `whiteHandicapBonus` 0, so the two cannot differ |
| A position that repeats in a long cycle | Allowed. The app then offers to end the game without a result | Not possible |

Two analyses can be compared only when both used the same rule set. Research inside a problem always uses Chinese rules: a move in one's own territory then costs nothing, so playing out a refutation does not change the score.

## KataGo facts the code relies on

From the [analysis engine](https://github.com/lightvector/KataGo/blob/master/docs/Analysis_Engine.md) and [GTP extension](https://github.com/lightvector/KataGo/blob/master/docs/GTP_Extensions.md) documents, read on 2027-01-02. The questions and answers that the app uses were tried with 1.19.0.

- One query or result per line. Results arrive in any order, so match them by `id`.
- `terminate` stops a query. It is answered at once, but a partial result of the stopped query can still follow.
- Values are from the perspective set by `reportAnalysisWinratesAs` in the config file. Set it, do not assume it.
- `chinese` means simple ko. `chinese-ogs` and `chinese-kgs` mean positional superko, with the same area scoring.
- After a move it takes the other player to be next, whatever `initialPlayer` says. Where a record says something else, `app` sends the stones as a start position.
- `korean` means territory scoring with simple ko, and is the same as `japanese` for KataGo.
