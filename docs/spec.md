# Tengen — a desktop agent for learning Go

Product spec v0.15 · 2027-01-02 · draft

The user wrote v0.1 in Korean on 2026-12-31; this is its translation with what the user added on 2027-01-02:

- v0.2: problems have [levels of difficulty](#levels-of-difficulty), and the [19×19 game against KataGo](#the-1919-game-against-katago-required) is required.
- v0.3: the app speaks [four languages](#languages).
- v0.4: games are played by [Korean or Chinese rules](#korean-and-chinese-rules). Version 0.1 had Chinese rules only.
- v0.5: the four levels are agreed, and Chinese rules are offered first.
- v0.6: explanations come from any service with an OpenAI-compatible API. Before, the first version had one provider.
- v0.7: after a failure the solution stays hidden until the user asks to see it, also in the answer to "Why was that wrong?". Added for the next steps of the window: [graph, recommended moves](#estimates-on-the-screen), [home and first start](#home-and-first-start).
- v0.8: in a problem KataGo answers only in the area that the problem is about. Before, it could play elsewhere, and did so as soon as it took the stones for safe.
- v0.9: game records are sorted by how the game ended and can be replayed from any move. KataGo can play on from there. The colour of the user can be drawn by lot.
- v0.10: records are listed with their last position and can be searched and sorted. Explorer and chat have a width of the user's choice, the letters three sizes, and the connection to the LLM service can be tested.
- v0.11: short [lessons](#lessons) explain the ideas of the game, and the app [recommends where to begin](#where-to-begin).
- v0.12: KataGo is [measured and can be replaced](#which-katago-and-how-fast) by one that is on the computer already.
- v0.13: users can [import problems](#problems-of-the-user) of their own.
- v0.14: the lessons follow a [curriculum](#curriculum) that goes on to shape, opening, joseki, fighting, the endgame and a few classic problems.
- v0.15: KataGo plays at one of [five strengths](#how-strong-katago-plays), from introductory to pro.

Details marked "proposal" were taken for the user and can still change; see [decisions](decisions.md#taken-for-the-user).

> "Why can't I play hane here?"
> "Try it. I will answer as White."

Tengen is an app for learning Go in which users play out the result of a move, ask for the reason, and try again from the same position. The name is that of the centre point of the 19×19 board (天元). <!-- lang-ok: the name --> Solving problems, playing games and asking questions all happen on one board.

## 1. Promise of the product

The first users know the basic rules and study alone, by solving life-and-death problems or reviewing games with an AI. They want to know how the opponent refutes a move that is not in the solution, and where the recommended move and their own part ways.

| Confirmed direction | Proposal for the first version |
| --- | --- |
| A native desktop app in Blood first; GPUI if the choice falls on Rust | Verify on macOS with Apple silicon first |
| A local KataGo calculates moves, an LLM API explains them | The user brings the service and its key (BYOK): any service with an OpenAI-compatible API, also one on the own computer |
| **A 19×19 game against the local KataGo is required** | Part of the release criteria of every phase. When time is short, ship fewer problems, never without the game |
| **Lessons on the ideas of the game** | Short pages with a board and an exercise, in the same four levels as the problems |
| **Korean and Chinese rules** | The user chooses before each game |
| **Life-and-death problems by level of difficulty** | Four levels. 30 reviewed problems for the private test, then 100; every level has problems each time |
| **The app in English, Chinese, Korean and Japanese** | All four from the private test on |

The first version succeeds if users see the refutation that makes their move fail, and can then solve the problem again without hints.

## 2. Main learning flows

### Playing a problem to its end

1. The user picks a level and opens "Black to play. Save the black stones in the corner." The target stones are outlined; solution and evaluation are hidden.
2. Black plays the first move. If a reviewed answer exists, White plays it at once. Another move does not end the attempt.
3. The user asks "Doesn't blocking here live?" The app freezes the current position and builds a separate variation from the candidate move that the user points at.
4. The agent shows the refutation one move at a time. The user can stop at any point and play another move.
5. "Back to the fork" returns to the position just before the question. "Start over" begins the same problem without hints.
6. The result shows the first move that differed and what the user played. The reviewed solution appears beside it when the user asks to see it. If hints were used, the problem is scheduled for review.

Hints come in three steps. The first names only the idea to look for. The second highlights the stones that matter. The last reveals the first move. The solution is not shown while the attempt is open, nor after a failure before the user asks to see it.

### Levels of difficulty

Every problem has one level. The user can pick any level at any time; none is locked.

| Level | Depth to read | Mainly about | Rank, as a guide |
| --- | --- | --- | --- |
| Introductory | 1–3 moves | Two eyes, telling false eyes, atari and capture | 18 kyu and weaker |
| Elementary | 3–5 moves | One vital point, widening and narrowing the eye space, throw-in | 17–10 kyu |
| Intermediate | 5–9 moves | Snapback, shortage of liberties, recapture under the stones, two or more tempting wrong moves | 9–1 kyu |
| Advanced | 9 moves and more | Combined techniques, many branches | Dan |

- Depth counts the moves of both sides in the reviewed main line up to the node where the result is confirmed. Between two levels, the number of first moves that need a refutation and the kind of technique decide.
- The reviewer sets the level, and it is recorded with the version of the problem. It is never derived from KataGo's search or from an LLM.
- Every level has problems to live and problems to kill.
- The list shows per level what is solved, what is due for review and what is left. The next problem comes from the same level; the app only suggests moving to another.
- If the success rate in the private test contradicts the order of the levels, the level of that problem is reviewed again.

### Problems of the user

Users can import problems as SGF, also a file with many of them. They are for this user only.

- The app grades them by the variations of the file and by nothing else. It reads the marks that are usual for this (`RIGHT` in comments, words such as "correct" or "wrong" in the four languages, `BM`), and without any the main line is the solution. A move that the file does not have is not graded.
- A position without a clear solution is left out. The app does not invent one.
- The user says which stones a problem is about and how hard it is. The goal follows from the stones.
- They stand in a group of their own, can be deleted, and do not count in the numbers for [learning](#7-checking-that-users-learn), because nobody has reviewed them.

### Lessons

A lesson explains one idea, such as the tiger's mouth, the ladder, the net, ko or seki. It has one to four pages, and each page has a board. Some pages show moves one after another. Others are an exercise: the user plays on the board, and a wrong move gets its refutation.

- Lessons have the four levels of the problems. None is locked.
- A lesson is done when the user has seen its pages and solved its exercises.
- What a page claims about the life or the connection of stones, and every exercise, are checked by calculation. Openings, joseki, the endgame and classic problems have no result that the app's solver could prove. Their moves are compared with KataGo when they are written, and until a person has reviewed the lesson, the app says that nothing in it is proved. A person reviews the words and the level before a release: no program reads whether the words say the same.
- Lessons say nothing about how well somebody plays and do not count in the numbers for [learning](#7-checking-that-users-learn).

### Curriculum

Most textbooks teach in one order: rules, reading, shape and the first joseki, opening and attack, endgame. Reading goes on all the way, and joseki come late. The first side of the explorer shows this order for each level: the lessons by subject, and the problems of the level as one step among them.

| Level | Before the problems | After the problems |
| --- | --- | --- |
| Introductory | Rules, connecting and cutting, capturing, two eyes | |
| Elementary | Ladder breakers, snapback, races, seki, eye space | Good shape, corner before side before centre, a base, the 3-3 invasion, one joseki |
| Intermediate | Shapes inside an eye, an eye against none | Hane, a second joseki, attack, invasion and reduction, sente and gote |
| Advanced | Under the stones | Judging who is ahead, classic problems |

- A joseki is explained by its reasons. The app is no dictionary of variations.
- **Classic problems** come only from books whose protection has ended, and from a scan that anyone may use. They show the answer of the book move by move and grade nothing: only reviewed variations grade a problem.

### Where to begin

The user picks a level at the first start. The app then recommends the order that most textbooks have: the lessons about reading, the problems of the level, its other lessons if it has any, and a 19×19 game. The home page shows these steps and the next thing to do. It is advice: everything stays open at any time.

- What was failed today does not hold the user up. It comes back on another day, and the next step is recommended meanwhile.
- When a level has nothing left, the app names the next one.

### The 19×19 game against KataGo (required)

The user confirms colour (or has it drawn by lot), rules and komi and plays KataGo on a 19×19 board from the first move to the end. This is in every build from the first demo on. A game must be playable to its end without API key and network. When the user asks a question, the next move of the AI waits, and a research branch opens from the current position.

- Compare with my move: the move played and its alternative are analysed from the same position. The app shows the expected difference in points and the main variations.
- Play it out: the user continues freely, in the research branch only. Returning to the main line restores the turn and the record.
- KataGo plays on: from any position of a game KataGo plays both colours, in a research branch, until both pass, the same position comes back, or the user stops it.
- End of the game: by resignation or two passes in a row. After passes the players confirm the dead stones, and the game is counted by its rules; if they disagree, play resumes. The final result and an estimate by the engine are kept apart.
- Review: records are sorted into games in progress, won, lost, drawn or without result, and opened files. The list shows the last position of each game and can be searched, narrowed to one of these kinds, and sorted. The moves can be replayed from any point. The user bookmarks positions and exports the game as SGF. The same position can be opened again in the next session.

### How strong KataGo plays

The user chooses it before a game. Without a choice it is the level of the user, and after that the last one chosen. The record names the rank.

| Strength | Plays like people of about |
| --- | --- |
| Introductory | 20 kyu |
| Elementary | 14 kyu |
| Intermediate | 5 kyu |
| Advanced | 3 dan |
| Pro | No person: KataGo as well as it can, which is better than professionals |

Only the moves of KataGo in the game are at that strength. Estimates, recommended moves, answers to questions and the play in a research branch always come from the full strength, because the user learns from them.

### Estimates on the screen

- The graph of the lead is off while a game is being played and can be switched on. After the end and in a review it is on. It says that it shows estimates of KataGo, and a move without an analysis stays empty.
- Recommended moves and the areas that KataGo expects can be switched on, also during a game. The user can ask about a move that is shown: "Why is this move good?"
- None of this is there while a problem is being solved.

### Korean and Chinese rules

Both are supported from the private test on. Chinese rules are offered first. The rules are chosen before the game and do not change during it.

| | Korean | Chinese |
| --- | --- | --- |
| Counting | Territory and prisoners; dead stones count as prisoners | Area: living stones and the points they surround |
| Points inside a seki | Do not count | Count |
| Passing and moves inside one's own territory | A move there costs a point | A move there costs nothing once the neutral points are filled |
| Komi offered first | 6.5 | 7.5 |

- The result shows how it came about in the terms of the chosen rules: territory and prisoners, or area.
- Comparisons, estimates and explanations during a game use the rules of that game.
- The SGF records rules and komi. A record that names no rules, or others than these two, asks the user instead of assuming one.

### Languages

The app supports English, Chinese, Korean and Japanese.

- It starts in the language of the system, and in English when that is none of the four. The user can change it in the settings at any time, without losing the position on the board.
- Everything the user reads is translated: screens, errors, notices, goals and hints of problems, and the explanations of the LLM, which answers in the language of the app.
- Go terms follow one glossary per language, so that screens, problems and explanations use the same word for the same thing.
- Questions can be typed in all four languages, with the input methods of Korean, Japanese and Chinese.
- A text that is missing in one language stops the release. Showing another language instead is not a solution.

## 3. Screen

### Home and first start

- The app opens with a home page: the [recommended next step](#where-to-begin), go on with what is open, what is due for review today, and the progress per level.
- On the first start one short page asks for the language, with the one of the system already chosen, and the level to begin with. After it a short introduction shows how the app is used. Both can be skipped.

### Areas

| Area | Default behaviour |
| --- | --- |
| Navigation on the left | Continue, lessons and problems by level, 19×19 game, game records, settings |
| Board in the centre | Preview of the move, last move, target stones, numbers and marks of variations |
| Below the board | Previous and next move, back to the fork, back to the main line, try again |
| Study panel on the right, which can be folded away | Goal and level of the problem, hints by step, conversation, evidence from the analysis |

When space gets tight, the navigation collapses first. During research the top shows where the user is, such as "Research · branched from move 47 of the game". Selecting a coordinate in the chat moves to that position and highlights the point. Colour of stones or heat map is never the only sign of a state.

## 4. How problems are judged

KataGo's evaluation of the whole board can differ from the local goal of a problem. Giving up the corner for profit outside can be good in a game, but is no reason to count "save the corner" as solved.

| Situation | What the app does |
| --- | --- |
| Matches a reviewed solution or refutation | Plays the reviewed answer, and grades at a node with a confirmed result |
| Legal move outside the reviewed tree | Switches to free research: KataGo answers within the area of the problem, and nothing is marked wrong automatically |
| KataGo passes in that area | Says so and why: it sees nothing left to do, or a ko keeps it from answering. That is no verdict. Offers the way back to the reviewed fork |
| The result depends on ko, seki or an outside connection | Names the condition and keeps it apart from unconditional life and death. Not among the first graded problems |
| Analysis stopped or timed out | Keeps the board and offers to try again. Records no failure |

The first set consists of problems to live and to kill in the corner and on the side, with clear borders. Each of several solutions is reviewed and registered. Moves that turn up often in free research without being registered are collected as candidates for review.

### Problem data and rights

- Candidates for distribution: problems made for Tengen, material whose terms of reuse are confirmed, and problems restored directly from originals whose protection has expired.
- Review: record source and terms → check start position and turn → analyse candidate moves and refutations → a human reviews the variations → set the level → give a version.
- Required data: problem ID, version, original source, grounds for use, start position as SGF, turn, coordinates of the target stones, goal, accepted results, reviewed variations, hints, level. Goal and hints in all four languages.
- Modern problems: collect positions from KataGo's games against itself in which the life of a corner is at stake after a joseki, such as a 3-3 invasion. Include one only after checking that the whole board and the cut-out problem give the same result.

## 5. Engine and agent

| Part | Responsibility |
| --- | --- |
| Core of the app in Blood | Turn, illegal points, captures, ko and repetition, counting by Korean and Chinese rules, move tree, reading and writing SGF |
| Blood `pkg/ui` | Drawing the board, input of points, conversation, replay of variations |
| Local KataGo | In a process of its own, JSON over standard input and output: candidate moves, expected difference in points, variations. The opponent in the 19×19 game |
| Agent | Fixes the position a question is about, requests analysis, checks answers, connects explanation and screen |
| LLM API | Explains analysed variations at the level of the user, suggests what to do next |
| SQLite and the key store of the system | Games and solving history in the local database, API keys apart from it in the key store |

### Rules for the agent

1. When it is unclear which point "here" is, ask the user to point at the board.
2. Compare two moves with the same rules, komi and start position and a similar amount of search. Show with each number whose perspective it has, and that it is an estimate.
3. The LLM selects variation IDs and move numbers from the analysis. The core replays them and confirms that they are legal before they are shown.
4. Without enough evidence for a concrete explanation such as "false eye", "ladder" or "seki", show only the confirmed refutation.
5. Every request carries the ID of its position. If the user takes back a move or opens another problem while waiting, the earlier answer cannot change the new board.
6. Moves played while explaining go into the research branch only. In the main line the user confirms their own moves.

### Which KataGo, and how fast

- KataGo and its network are in the app, so nothing has to be downloaded and the first game needs no network.
- At the first start, as soon as KataGo has nothing to do, the app measures with KataGo's own benchmark how many threads are fastest on this computer, and keeps the result. Whoever needs KataGo or opens a board comes first: then the measuring stops and is done another time. The user can repeat it in the settings, and when they stop it, it does not begin by itself again until the next start.
- The app looks for other programs and networks of KataGo in the usual places and lists them in the settings. The user can choose one of them or any other file. One that does not run is replaced by the KataGo in the app, and the app says so.
- An app without KataGo uses one that it finds, and the next one if that does not run.

### Offline use and privacy

Once engine and network are installed, games, problems, reviewed hints and replay of variations work without an API key. Before the first external call the app says what is sent. By default that is only the question, the position it needs and the analysis. Real names, event names and comments in an SGF and the whole conversation are left out by default. When the API fails, the local game goes on.

## 6. Order of work and release criteria

### Phase 0: technical check of Blood

A demo on one screen: place stones on a 19×19 board, get KataGo's answer, ask a question in Korean and read the answer as it streams in.

- [ ] User and KataGo can take turns on a 19×19 board.
- [ ] The four corners and the centre are hit exactly after changes of window size and display scale.
- [ ] While the engine calculates, composing Hangul, moving the window and cancelling the analysis work.
- [ ] Composing text works for Japanese and Chinese, and all four languages are displayed correctly.
- [ ] After the engine is killed it can restart from the current moves.
- [ ] Answers of the LLM arrive through the network API of the system or a verified TLS implementation.
- [ ] The app for distribution runs on a Mac without developer tools.

If something cannot be solved with Blood, isolate that feature first. The 19×19 game against KataGo is not a feature to isolate or postpone. Consider moving to Rust and GPUI when native input, rendering or communication with processes keeps a limit that blocks the release. The SGF test games and the tests of the engine protocol are reused on both sides.

### Phase 1: private test

- [ ] All 30 problems have a source, reviewed variations, refutations, hints and a level.
- [ ] Each of the four levels has problems to live and problems to kill. Proposal: 8 introductory, 10 elementary, 8 intermediate, 4 advanced.
- [ ] The user can pick problems by level and see the progress per level.
- [ ] Every level has lessons, and a person has reviewed each of them.
- [ ] The user can play a move outside the solution, go through free research and return to the problem.
- [ ] A 19×19 game against KataGo is played from the first move to the count, without API key and network, once by Korean and once by Chinese rules.
- [ ] The same final positions are counted correctly by both rules, including prisoners, dead stones and seki.
- [ ] A saved SGF opens again with the same stones, turn, rules and komi.
- [ ] Taking back and switching problems during a question, repeatedly, never mixes an earlier analysis into the main line.
- [ ] The main learning flow can be completed without API key or network.
- [ ] Screens, problems and hints are complete in all four languages, checked by someone who reads the language.

### Phase 2: public release

Extend the reviewed problems to 100, with more in every level. Proposal: 25, 30, 30, 15. Verify the 19×19 game again on a fresh computer, from installation to the end of the game. Check license notices for engine and networks, and the sources of the content. Verify the way from installation to the first solved problem on a fresh computer. Before going public, check that name and bundle identifier are not taken.

### Later

Problems made from the user's own games, a separate life-and-death solver, teaching games that adapt to the user, Windows and Linux. An online server and training networks are out of scope for the first version.

## 7. Checking that users learn

The most important number: of the problems failed at first, how many are solved without hints on a later day. The denominator is the problems actually tried again; the share of those never tried again is shown next to it. Undecided results do not count as wrong. The numbers are split by level, so that easy problems do not hide the others.

The private test also asks whether users can say in their own words why their first move failed after seeing the refutation. Records are calculated on the device and shared only if the participant agreed.

## References

- [Native UI guide of Blood](https://github.com/anomalyco/blood/blob/v0.0.28/docs/guide/ui.md)
- [GPUI](https://www.gpui.rs)
- [KataGo analysis engine](https://github.com/lightvector/KataGo/blob/master/docs/Analysis_Engine.md)
- [KataGo license](https://github.com/lightvector/KataGo/blob/master/LICENSE) and [license of the official networks](https://katagotraining.org/network_license/)
