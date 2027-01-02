# Architecture

Tengen is a native desktop app in Blood. This page says which part may use what, and which promises hold across parts. The [architecture guard](#the-guard) enforces the table below. What the app does is in the [spec](spec.md).

## Packages

One workspace member per row. A folder appears with its first file.

| Folder | Package | Layer | Capabilities at most | Packages of Blood | Content |
| --- | --- | --- | --- | --- | --- |
| `packages/core/` | `tengen.core` | core | - | - | Go rules, board, captures, ko, scoring, move tree, SGF, problems with their difficulty, grading |
| `packages/app/` | `tengen.app` | app | - | - | Use cases: solve a problem, play a game, research branch, ask a question. Takes actions and events, returns requests for the adapters |
| `packages/engine/` | `tengen.engine` | adapter | `Clock`, `Env`, `Fs`, `Process` | - | KataGo as a child process, JSON over standard input and output |
| `packages/coach/` | `tengen.coach` | adapter | `Clock`, `Env`, `Fs`, `Process` | - | The LLM service of the user, through the `curl` of the system |
| `packages/store/` | `tengen.store` | adapter | `Clock`, `Env`, `Fs`, `Random`, `Stdio` | `sql`, `sql.sqlite`, `ui.desktop` | Games and solving history in SQLite, problem files, API keys in the keychain, file dialogs |
| `packages/gui/` | `tengen.gui` | adapter | `Clock`, `Env`, `Fs`, `Process`, `Scheduler`, `Stdio` | `ui`, `ui.app`, `ui.tokens` | Window, board, chat |
| `packages/tengen/` | `tengen` | bin | `Clock`, `Env`, `Fs`, `Process`, `Random`, `Scheduler`, `Stdio` | `sql`, `sql.sqlite`, `ui`, `ui.app`, `ui.desktop` | `main`: provides the adapters to the use cases |
| `packages/solver/` | `tengen.solver` | tool | `Env`, `Fs`, `Stdio` | - | Solves life-and-death problems completely and reads out captures, to check the files in `content/` and to find new ones. Not in the app |

Problem data is in `content/`, not in a package.

### Layers

`core` ← `app` ← `adapter` ← `bin`. A layer uses itself and what is left of it. These make it stricter:

- Adapters do not know each other. The screen asks a use case, never KataGo or the LLM.
- A `tool` is for development and uses only `core`. Nothing of the app depends on it.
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
| `draft` | A problem in a file of the user: which lines its marks call right or wrong, its target and goal, and the file that the app keeps |
| `lesson` | A lesson with its subject and its pages: words, a board, moves to look at, or an exercise (`Drill`) |

## The use cases

`State` holds everything the app knows. It changes only by `act` (what the user does) and `hear` (what an adapter reports), and both return requests. Time is an event too, `Tick`, so tests decide how late it is.

| File in `packages/app/src/` | What it holds |
| --- | --- |
| `messages` | Actions, events, requests |
| `service` | The LLM service: its address, its model, and to whom a key belongs |
| `state` | The state, and the position on the board: a problem or a game, with at most one research branch on top |
| `update` | The use cases |
| `study` | A question with its evidence, and the check of an explanation |
| `history` | Results of problems: what is due again, which problem comes next, and the number that shows learning |
| `katago` | Which KataGo runs, what happens when it does not, and when it is measured |
| `own` | Problems that the user brings along: asking about them one by one, keeping and deleting them |
| `lessons` | A lesson that is open, and the recommended way through a level (`course`) |
| `view` | What KataGo can show about a game without being asked: recommended moves, areas and the lead after each move. Nothing of it is there in a problem |

- **What KataGo calculates is derived, not commanded.** After every change `reconcile` lists what the state needs: the next move of the game, an estimate of dead stones, an answer in the branch, evidence for a question. Requests that are no longer needed are stopped, missing ones are sent. An answer counts only while its request is waiting, so late and double ones fall away in one place.
- **The first start is over when settings are saved.** Without any the app opens with `Welcome`, and nothing is saved there before `Begin`, so that leaving the app in the middle shows it again. Later it opens with `Home`, and the introduction can be opened from the settings, where a new language is saved at once (`State.first_start`).
- **Nothing moves the board under the hands of the user.** A replay (`State.replaying`, one move each `REPLAY_MS`) and KataGo against itself (`Research.watch`) end with the next action of the user, whatever it is, and with the first letter of a question, also one that is still being composed. A click on the board then only stops them and plays nothing, because the position can have changed a moment before. For one more interval after KataGo ended its game this stays so (`State.held`). Asking KataGo again after a missing answer goes on with its game; when it stops for good, the game with itself is over.
- **The game waits** while a branch is open or a question is being calculated. A question while KataGo is about to move opens a branch, so its move comes only when the user goes back to the game. The question itself belongs to the main line and keeps its answer.
- **A question is fixed to its position** when it is asked. Evidence comes from the reviewed tree when it knows the move, without KataGo; otherwise from KataGo. One search of the position finds the best move; then the position after the asked move and the one after the best move get the same search, because estimates from searches of different size cannot be compared.
- **In a problem that is open nothing is given away.** About a move the user points at the answer says whether it is right, never how the solution goes on; that shows only after `ShowSolution` or after solving it. What was seen counts as help for the rest of the day, also after a restart (`Help`). A question without a point asks for one instead of showing the best move, and the best alternative is not calculated.
- **Explanations name moves by marker.** The LLM writes `{A2}` for the second move of variation A; `checked_text` puts in the point. `{A=}`, `{A%}` and `{A*}` stand for the lead, the chance to win and the first sight of the network; `app` hands them over as values (`Piece`), and the window writes them in the words of the language. A sentence is left out when it has any other number, in digits or in words, an unknown marker, or a technique such as a ladder that `techniques_in` did not find in the evidence, or when it says that stones live or die: nothing could check that it agrees with the reviewed tree, so the screen shows the result from the tree itself. The list of words cannot be complete, which is why the LLM is also told not to write such sentences. Recognizing words needs the language, so the screen passes a function for it from `packages/gui/src/text/`.
- **The engine is started again by itself** up to three times without an answer in between; then the user decides. When two answers in a row did not come in time, "try again" starts another one.
- **Counting:** KataGo proposes whole chains as dead. The first click of the user marks all stones that usually die together, a click on a marked one gives back its chain. The guess at a seki follows the dead stones, except where the user has set it.

## The engine

`packages/engine/` runs KataGo as a child process and translates between its JSON lines and the requests and events of `app`. The main loop calls `Engine.poll` again and again; no call waits.

- Which files are started is the decision of `app` (`State.engine_setup`): those of the user, or those of the app where a path is empty.
- All settings are arguments (`options_for` in `engine.blood`), with `/dev/null` as the configuration file. KataGo writes no file.
- Every query asks for the lead, the chance to win, the ownership where it is needed, and the policy: how likely the network finds each move before any search. The policy names every point, so the move of a question has a share also when the search never tried it. In a problem none of these numbers is shown or sent, because they judge the whole board and not the local goal.
- **In a problem it stays in the area of the problem** (`Problem.area`): the target and what can be reached from it without crossing the chain around it. Every other point is in `avoidMoves` for both players, for one move when it answers and for three in the variations of a question (`LOCAL_ANSWER`, `LOCAL_LINE`). Not for longer: with the board closed to the end, the search takes the territory outside for finished, and the fight hardly changes its result. A variation ends before the first move elsewhere, or with the first pass (`State.local_part`).
- **A game against a level** asks with `Query.people`. The second network in the folder of the app (`human.bin.gz`, `-human-model`) then says how often people of that rank play each move (`Analysis.people`), and `State.like_people` draws one that the core allows. The candidates and the lead in the same answer are still those of KataGo itself. The rank is in the record as `BR` or `WR`; no rank means full strength.
- A KataGo that ends, or hangs for three minutes, before it is ready is started once more without the second network (`Engine.instead`), so that a damaged file of it never stands in the way of a game. `EngineReady` says whether the network is there. Without it no game against a level begins, and one that is open waits until the user has KataGo started again or chooses another.
- It counts as started when it answers `query_version`, which it does after loading the network. That took 12 to 41 seconds.
- It counts as dead when it ends, when it has not started after three minutes, or when it does not confirm one of the stopped questions within 20 seconds. Then it is ended and `EngineStopped` goes to `app`, which decides about a new start. How long an answer may take is the business of `app`.
- **The measuring is another process** (`tune`): `katago benchmark` with the same files. `app` starts it when KataGo is idle, no board is in front, also not that of a lesson, and no game is waiting to go on (`tune_when_idle`), and stops it before the next question. It took 10 seconds on the first computer and writes no file.
- **The search for other files** (`find`) looks for names in known folders and starts nothing. Networks that imitate people by rank are left out.
- It ends with the app. If the app is killed, its input closes, and KataGo ends by itself.
- Tests with the tag `live_katago` play a whole game by each rule set with the use cases and the real KataGo, and compare the count with KataGo's estimate. Another one plays far away from a problem again and again and sees that KataGo does not follow.

## The coach

`packages/coach/` asks the LLM service of the user for an explanation and hands on the text as it arrives. Like the engine it has a `poll` that never waits. One question is under way at most.

- **Any service with the protocol of Chat Completions works**: `POST <address>/chat/completions`, answered as a stream. Nothing in the code depends on one provider. The request holds only `model`, `stream` and `messages`, because services disagree about everything else, even about the name for a limit of tokens.
- The service is an address and the name of a model (`service` in `packages/app/src/`). `clean_address` refuses `http` except for this computer and the private network around it, and everything that could change the configuration of `curl`. Six addresses are offered, every other one can be typed.
- **A key belongs to one origin** (scheme, host and port). Another address never gets the key of the first one. That questions may be sent is one permission for all services: the user chooses them, and the settings name the one that gets the questions now.
- A well-known service counts as soon as it is picked, with the model that was used there before (`Settings.services`). An address that is typed counts when it is saved.
- **A key that the system does not hand out is an error of its own** (`KeyLocked`), and nothing is sent. A request without the key would come back as if the key were wrong.
- "Test the connection" asks the service for one word (`TestService`). Nothing of the user is in the request, and it is sent only when the user presses the button.
- The request goes through `/usr/bin/curl` with its configuration on standard input. Arguments hold neither the key nor the question, because other programs can see them. `.curlrc` of the user is not read, redirects are not followed, and a server nearby is asked without a proxy.
- The LLM gets the question, the position, the variations with their moves, the estimates, and the techniques the core found in each variation. Names, comments and the rest of the game are not in `Question`, so they cannot be sent.
- The answer counts only when the model ended it itself (`finish_reason` is `stop`), HTTP said 200 and `curl` ended without an error. Anything else is a failure, and `app` drops the text so far.
- Failures are told apart by the status of HTTP, never by their sentences, which differ between services. They become a `CoachTrouble`, and the screen has the words for it. What the service itself gives as the reason is shown below in its own words (`Answer.reason`), one short line without the key: every word with a star or with eight letters in a row from the key is left out.
- What a model thinks aloud between `<think>` and `</think>` is not handed on.
- No test calls a service. A script stands in for `curl`.

## The program

`packages/tengen/` runs one loop. In each round, 50 ms at most while nothing happens, it lets the window handle its input, asks engine and coach what has arrived, tells the time, and carries out what the use cases request.

- Answers are heard before the time. One that arrived while a dialog of the system was open is then not late.
- The program finds KataGo and the problems in `Contents/Resources` of its own app.
- Data is in `~/Library/Application Support/Tengen/tengen.db`. When it cannot be opened, the app runs with a database in memory and says that nothing is saved.
- `TENGEN_DATA=<folder>` makes a trial run: another folder for the data, and a keychain in memory.

## The store

`packages/store/` keeps what stays when the app is closed. `carry_out` takes the requests of `app` and returns the event, if there is one.

- Games, results and settings are in one SQLite file. Each game is saved after every move, as SGF with a few columns for the list. The last position, for the picture in the list, is not stored: while the list is shown, `app` asks for `READ_AT_ONCE` games in each round (`ReadBoards`).
- The schema is a list of migrations. A new version is added at the end and tested with a database of the version before. A file of a newer app is refused, not changed; the app then runs without saving and says so.
- API keys are in the keychain of macOS only, one for each origin of a service. A key is read for a request to the LLM and never kept in the state. Reading can make the system ask the user, so which origins have a key is written in the settings, by name only (`Settings.keys`).
- Problems are files `content/problems/*.sgf`. One that `core` refuses is skipped and named in the log. The gate solves every problem again ([problems](problems.md)), so a release cannot contain one. Lessons are `content/lessons/*.sgf` and are treated alike.
- Problems that the user imported are in the table `problems`, as the file that `core` wrote for them. They are never sent anywhere or put into a release.
- Files of the user are read up to 2 MB, and only when the user picks them in the dialog of the system.

## The window

`packages/gui/` draws the state and turns input into actions. It never changes the state: `draw` reads it, and `Ui.on` returns the action that the main loop gives to `app`.

| File in `packages/gui/src/` | What it holds |
| --- | --- |
| `window` | Messages, what only the window knows (typed text, forms, a question like "really resign?", the finder), the areas of the window with their edges, the tabs |
| `bars` | What is above and below the board: whose turn it is, what can be done, the graph of the lead, and the menus (`menu_rows`) |
| `sidebar` | The explorer with the curriculum, the problems or the games, the list of moves, and the line at the bottom with the state of KataGo and the coach |
| `finder` | ⌘K: everything that can be opened or done, found by a few letters (`commands`) |
| `board` | The board: points to places and back (`Grid`), everything marked on it (`marks`), and the small boards of problems and variations (`draw_diagram`) |
| `compose`, `flow` | Places to write, and how a text is parted into lines, with the moves in it that can be clicked |
| `chat` | The chat beside the board: task, hints, result, count, questions with the steps of their answers, and the field for the next one |
| `own` | The page that asks about an imported problem |
| `lessons` | The page of a lesson, the curriculum in the explorer, and the recommended steps on the home page |
| `start` | The home page (the next problem and the last game as two boards, `going_on`, what is due, a bar for each level) and the introduction of the first start |
| `pages` | Problems, new game, and the settings in four parts (`Part`) |
| `records` | The table of game records: what is listed and in which order (`listed`), and which columns have room (`columns_for`) |
| `look` | Colors, fonts, buttons, marks. Each language has its own font, because one Chinese character looks different in Chinese and Japanese |
| `text/` | The words in four languages, the glossary for the coach, and `claims_in` |

- **`marks` is one function from the state to what is drawn**, so tests compare values, not pictures.
- **`claims_in` finds what a sentence of the LLM claims**: numbers in words, life and death, techniques, and moves without a marker, such as a pass, playing elsewhere or resigning. It searches for the words of all four languages whatever the language of the app, because an LLM can slip into another one. When in doubt it finds a claim, and the sentence is left out.
- **Every place to write is the same component** (`compose`). The fields of `ui` have one line, no secrets and no choosing by the pointer, and its editor gets no letters in the loop of `ui.app`. So a field of `ui` works unseen: it takes letters, composes, copies, pastes and undoes. Lines, caret and choice are drawn by the window, which takes the pointer and the keys for the caret. Two clicks choose a word, in an address, a model or a key all of it.
- A typed API key is stars, also for the field of `ui`, so copying gives stars. It is forgotten when it is saved or another screen is shown.
- In a question Enter sends and Shift+Enter begins a line. Neither does anything while letters are composed, nor within `SETTLE_MS` after that, when the key that ended the composing can still arrive.
- It follows the appearance of the system, or the choice in the settings. The program reads the setting of macOS once a second.

### How it looks

Like a development environment with agents: Cursor, Orca and killerwhale are the models. These keep new screens in line; the values are in `look`.

- **Panes on a dark ground.** Explorer, board and chat are areas with round corners and a gap between them, no lines. Only the finder and the names of signs lie higher and have a shadow. No gradient or texture.
- **Warm graphite**, as in killerwhale, so that the wood belongs to the window. Light is paper white with the same warmth.
- **Three sizes of text, told apart by weight too**, which the user can have larger together (`Look.scale`). A font comes from `Look.font` or `Look.mono`, and the height of what holds lines of text from `Look.grown`. Names of levels and tasks are large and strong, what one reads is bright, and only what one may skip is grey. English and Korean use the font of the system, of medium weight (`fonts`).
- **The board is of wood, with round stones**, in both appearances and also where it is small. It is the one thing with a material, and the user wants its colour left alone.
- **The place of everything is fixed**: the path and what every screen has at the top, explorer and moves on the left, tabs over the board, the chat on the right, the state of the agents at the bottom. A notice or an answer never moves the board.
- **Explorer and chat can be pulled wider or narrower and folded away.** The widths are in `Settings.panes`. `share_out` keeps them within limits and leaves the board its least size, so a width that was set in a large window does no harm in a small one. What needs the chat opens it. While it is folded, its notices are in the bar above the board.
- **A name is said once.** A page has its name on its tab, and the path is there for games and problems only.
- **What is rarely wanted waits for the pointer or the keyboard**: the cross of a tab behind, the sign that deletes a record (`Look.quiet_sign`). Its place is kept, so nothing moves. The right button opens a menu on a tab, a record and a point of the board; everything in it can be done another way too.
- **Only what the user has just done moves**, for 120 to 180 ms: a stone that is played or taken, a pane or a menu that is opened (`moving`). When macOS shall reduce motion, the window has none (`App.still`).
- **A problem is shown, not named.** Its row in the explorer has a small board, because many problems have the same task. No row names a technique, which would be a hint.
- **An empty page says what can be done next**, with a button for it.
- **What is open has a tab and keeps its state.** `app` holds it in `State.parked`: moves, branch and conversation. KataGo works only for what is in front.
- **The chat shows the work of the agents.** The question is on the right, each step is a line with a mark for its state, a variation is a block with its moves as they stand in code. Other questions are folded to a line.
- **Points, move numbers and figures are in the monospaced font** (`Look.code`), words in the font of the language.
- **Everything can be reached by ⌘K.** A new action of the board or a new page gets a `Command`. Keys are in `keys_of` only; names of controls and the finder show them from there.
- **Every control answers.** It gets brighter below the pointer, more so while it is pressed, and has a ring while the keyboard is on it. All three come from `Look.live`, which needs the `id` of the control; without that the library draws no ring. A parent with `clip_children` would cut the ring off.
- **A button that is only a sign has a name** (`Look.name_it`), which appears inside the window when the pointer has rested there for `TIP_DELAY_MS`, and goes at the next click.
- **Only stones are round.** States of agents have a tick, an arc that turns, a small dot, a square or a bar (`Look.mark`).
- **On the board a shape has one meaning**: square for the stones of the problem, triangle for a hint, ring for the move to play, cross for the move that went wrong and for dead stones, tick for the move of the solution, once the user has asked to see it (`Solving.revealed`). Where square and triangle meet, the triangle is inside.
- **The board can show what is not played.** While the pointer is on a move of an answer, the board shows the variation up to there, and the bar above it says so. It is in `Ui.peek` only: main line, branch and the view stay as they are, and anything the user does ends it.
- **What KataGo estimates says whose it is.** Its moves are blue squares with what each costs against the best, areas are small squares that grow with its certainty, and the line below the board names KataGo beside the figure. The line leads to a move with a click or by dragging, also when it shows no lead; a move that KataGo has not looked at is a gap.
- **An answer begins with what it comes to**: the cost of the move and the figures, then the sentences, then the variations. Moves are clicked inside the sentences (`flow`).
- **Few frames.** One filled button at most, for the step that comes next. Above the board a button is a sign with its word, and only the sign with a name where there is no room for the words (`names_fit`). What is rarely wanted is behind the three dots. Only choices, fields and the blocks of the chat have an outline, and no frame has another one in it.
- **Orange means one thing: the app waits for the user.** As a sign it is brighter than as letters (`beacon`), because shapes need less contrast. Blue marks points on the board. Red and green belong to results. Each of them comes with a shape or words.
- Contrast is tested for both appearances (`too_faint`, `unreadable_stones`), not judged by eye.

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
