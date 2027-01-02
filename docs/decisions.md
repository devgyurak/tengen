# Decisions

What the [spec](spec.md) does not decide. The user can overturn any row.

## Taken for the user

The user asked on 2027-01-02 to have the app built to the end and to hear about these afterwards. Each row was open. Most are settled by the option that was recommended before; rows marked **changed** are not, and say why. None of them is expensive to change.

| Question | Taken | Reason |
| --- | --- | --- |
| Distribution of the 30 and 100 problems over the levels | 8/10/8/4 and 25/30/30/15 | As proposed in the spec |
| Dead stones after two passes (**changed**) | KataGo's ownership estimate proposes them, and the user changes and confirms them. Where the two differ the app says so and offers to play on, or to play it out in a research branch. The user has the last word, and the result notes the difference | In a research branch proving a capture costs nothing, which matters by Korean rules. Without the engine the user marks the stones alone, so a game can always be counted. Before, the recommendation was to count from the position before the dispute; with a branch the main line never leaves it. The spec says play resumes: that stays possible, but nobody is forced to |
| Handicap games | No new ones. A record with handicap opens for review, and by Chinese rules White gets one point per handicap stone | The stones on the board count, not `HA`, which can say something else |
| A long cycle by Korean rules | When the same stones with the same turn come back, the app offers to end the game without a result. The user can also play on | Simple ko allows triple ko |
| Ko by Chinese rules | Positional superko, `chinese-ogs` for KataGo | It also ends triple ko, so a game never repeats |
| Chinese texts | Simplified | Traditional is a fifth set of texts, not a conversion |
| How users get KataGo and its network (**changed**) | Inside the app. `scripts/` fetches fixed versions and compares checksums when the app is built | The game needs no network, not even on the first day, and nothing has to be downloaded by the app. The recommendation was a download on first start because of the size and the license: the network is 98 MB, and its license allows passing it on with the notice, which the app includes |
| Strength of KataGo | One fixed number of visits | A choice of strength is close to "games by rank", which the spec leaves for later |
| Way to the LLM API (**changed**) | `/usr/bin/curl` of the system as a child process. The key goes through its standard input, never into its arguments | Blood's own TLS is unaudited at 0.0.28. curl of macOS checks certificates against the system, and streams. The network API of the system would need Objective-C code of our own |
| Use cases exchange data with adapters | `app` takes actions and events and returns requests, all plain values. The main loop hands requests to the adapters and brings their answers back | A late, double or missing answer is then one line of a test. Services would need a fake for each of them |
| Problem files | One SGF per problem, with properties of our own for what SGF does not know | Reviewers can open and check them in any Go editor, and the core reads SGF anyway |
| Explanations that name a technique | Only ko, ladder and snapback, and only when the core finds them in the variation. Net, false eye and seki are always left out | Nothing in the app can prove those three yet, and the spec says to show only the refutation then |
| Life and death in an explanation | No sentence of the LLM says it. The screen shows the result of a variation from the reviewed tree | A review showed that an explanation could contradict the tree next to it |
| When a failed problem counts as solved | Only after a clean solution on a later day. Taking a move back counts as help, because the reviewed answer was visible | The number that shows learning must not grow by copying |
| Packages: `ui.desktop` for the store, `curl` for the coach | `ui.desktop` of Blood has the keychain and the file dialogs, so no foreign code of our own is needed. `http` and the capability for the network are gone from the table | See "Way to the LLM API" |
| `bsqlite` gets `Clock`, `Fs`, `Random` and `Stdio` through `sql.sqlite` (`grants` in `workspace.blood`) | It is the implementation of SQLite in Blood that `sql.sqlite` consists of | Without it there is no database file |
| Problems that only a machine has checked | They can be solved and come back for practice, with a mark on the screen. Their results are stored as not reviewed and count in no statistics. Releases leave such problems out | The spec wants a person behind every grade. Without this the app could not be tried before the review |
| A key belongs to one origin, the permission to send to all services | Scheme, host and port for the key. The permission was for one origin first and was asked for again after every change | The address can be typed freely, so a key could go to a wrong place by a typing mistake. The user decided on 2027-01-02 not to be asked again when changing the service |
| `http` for an LLM service | Only for this computer and private addresses around it | Everywhere else the key and the question could be read on the way |
| What the request holds | Model, messages and `stream`, nothing else | Services with the same protocol refuse different extra fields |
| The look: a development environment with agents, like Cursor, Orca and killerwhale ([rules](architecture.md#how-it-looks)) | Warm graphite, round panes, explorer, tabs, a chat with the work of the agents, ⌘K. The board stays wooden | The user decided both on 2027-01-02, after a generic first design and a second one that looked like a printed Go book. The third one was neutral grey with lines between all areas, a rail of signs and a slate board. Beside killerwhale it looked thin and like a table, so the values of killerwhale apply |
| A solved problem takes no more stones | Clicks on its board do nothing and no move can be taken back. "Try again" and "Play it out" still work | The user asked for it on 2027-01-02. A failed problem still takes moves, because playing out why a move fails is what the app is for |
| Problems and games stay open in tabs, eight at most | A tab keeps moves, branch and conversation until it is closed or the app quits. A problem nobody has touched, or one that is over and was not asked about, gives its place to the next | Before, opening a problem threw away the conversation about the one before. More than eight cannot be told apart; the first one closes then, and games are saved anyway |
| Hiding the API key while it is typed | Each letter is a star | The user asked for it on 2027-01-02. `ui` 0.0.28 has no field for secrets, so the component for writing keeps the letters itself and gives the field stars. They are in memory until the key is saved or another screen is shown |
| Where the first 30 problems come from | Found by chance positions and solved completely by our own solver, `packages/solver/`. Ideas and levels are proposals that a person has to confirm | No problem of a book or a site may be copied, and KataGo gives estimates, not proof. The solver tries every move to the end |
| The solver is in Blood and belongs to the repository, in a layer of its own (`tool`) | The gate solves every problem again after each change. It has its own rules of capture and ko, so that a mistake in `core` shows | The user asked for Blood. A first version in C++ agreed with it on 5,589 problems and is not kept |
| Model for explanations | None is filled in. The user types the name that the service has for it | Names change every few months and each service has its own. A wrong one that the app suggests would fail without a reason the user can see |
| Name and place of the app's files | Bundle identifier `app.tengen`, data in `~/Library/Application Support/Tengen` | The spec asks to check the identifier before going public |
| Light and dark | Both, like the system unless the user chooses one | Contrast is tested in both. The wooden board stays as it is, a little darker |
| A game that goes on after two passes | The record notes it (`TGPO`), so that it does not open in the count again. `TGDD` notes that the players counted other stones as dead than KataGo | SGF has nothing for either |

## Made

| Decision | Reason |
| --- | --- |
| Any LLM service with an OpenAI-compatible API works, in the cloud or on the own computer | The user decided it on 2027-01-02, which replaces "start with one provider" and the Claude API of the first version |
| Problems are sorted by difficulty | The user decided it on 2027-01-02 |
| Four levels: introductory, elementary, intermediate, advanced, by the criteria in the spec | The user agreed on 2027-01-02 |
| Chinese rules with 7.5 are offered first, whatever the language of the app; then the last choice of the user | The user decided it on 2027-01-02 |
| Big features were pushed to `develop` directly after their review. Since the work on the window in four stages nothing is committed or pushed before the user asks | The user asked for the first on 2027-01-02, and later that day for the second |
| The graph of the lead is off during a game and on after it; recommended moves and areas can be switched on also during a game, with a question about a shown move; home is the first page; the first start asks for language and level and then introduces the app | The user decided these four on 2027-01-02. They are in the spec |
| A failed problem keeps its solution hidden. The board marks only the move that went wrong, and "Why was that wrong?" shows only the refutation. "Show the solution" puts it beside the own moves and on the board | The user decided it on 2027-01-02 after trying the version that showed it at once: who has failed may want to try again |
| In a problem KataGo is kept to the area of the problem for one move in an answer and three in a variation, not for the whole search | The user asked on 2027-01-02 to keep it there. Measured with the 30 problems of the app and 200 visits. Before, its first move was outside in 52 of 89 positions. Then 166 wrong first moves, its answer graded by `packages/solver/` as refuting, letting the mistake pass, or leading to ko or seki: 159, 1, 6 with a limit of one move; 157, 1, 8 with three; 138, 22, 6 with the whole search limited |
| KataGo may still pass in a problem, and the pass is a move in the branch | Without it, it would have to fill its own eyes when nothing is left to do. After it the user is to move. The panel says that it passed, and names a ko of the area in which it may not take back at once, without calling it the reason (`State.passed`) |
| The liberties outside the chain around a problem are not in its area | So KataGo cannot save that chain when the user fills them all. The solver takes it for safe as well, and every problem leaves it at least five |
| "KataGo plays on from here" is KataGo against itself, in a branch | The user asked for it on 2027-01-02. To play against KataGo from there is "play it out", which was there before |
| The colour by lot comes from the milliseconds at which the game starts | `app` has no source of chance, and nobody can hit a millisecond on purpose. The choice "random" is kept for the next game, not the colour that came up |
| Home page and first start are there before stage 2 | The user asked to see them on 2027-01-02. The graph and the recommended moves keep their place in the stages |
| The introduction has four pages: the choices, problems, the game, questions. It can be seen again from the settings, where the level to begin with can be changed too | One page for each thing that the app is for. Who skips it can come back |
| The home page shows two boards, the problem to solve and the game to play, and everything else small below them | The user asked on 2027-01-02 for a better design. Before, all parts weighed the same, the right half was empty, and the levels were the list of the explorer once more. `load` reads the last position of the five latest games that are not finished (`GameEntry.last`); the others are read for the list of records |
| Whoever has seen the solution has had help for the rest of the day | So has whoever took the move back, took a hint or asked about another move after the failure. Otherwise copying would count as solved without help, which is the main figure of the spec. The help is saved with its day, so that closing the app does not wipe it out |
| The home page shows a piece of a bar for each problem and counts only what is due | Results of problems that no person has reviewed are in no statistics, and today that is all of them. A number would stay at zero |
| The result takes the place of the hints | Triangle and tick would lie on the same point |
| A hint stays help for the rest of the day, also after "Try again" | Otherwise a problem counts as solved without help right after its first move was shown |
| "Next problem" goes back to a problem that is open and unfinished | Its moves would be lost, or it would be open twice |
| Permission to send questions is gone when no service was ever saved | It was given for services that the user chose |
| A well-known service counts when it is picked, without "Save" | The user asked for it on 2027-01-02. Nothing is lost: each service keeps its model and its key |
| Which services have a key is written in the settings | Before, every change of the service read the key. An app that is not signed by Apple then makes macOS ask each time |
| The reason a service gives is shown in its own words | "The service refused" left the user guessing with a right key: no credit, a key without a workspace and a wrong model all come as status 400 |
| Buttons above the board have a sign and a word, in two groups: the game, and looking into it. Resigning, saving and what KataGo shows are in a menu | The user asked for it on 2027-01-02. It replaces "buttons in bars are plain words" |
| The bars are as wide as the board, and at least 540 points | In a wide window the buttons were far from the board. In the smallest one the board is narrower than the words of a branch |
| The board is 28 points smaller where the height limits it | The graph needs the room. It has it also when it is off, so that switching it on does not move the board |
| The cost of a recommended move is written on the board, not its rank or its visits | Numbers on the board are numbers of moves. What a move costs is what a learner wants to know |
| Recommended moves, areas and the graph are switched per game and not saved | The next game begins without help. The lead of earlier moves is calculated only while nothing else is wanted and the board is in front, with 60 visits a move. Where KataGo has searched longer anyway, as for its own moves, that lead is taken: it is the better estimate, and calculating it again would only cost time |
| Which recommended moves are shown | KataGo's first choice, and others that got at least a tenth of its visits. None when it would pass: the bar says so | They come from one search, so their visits differ. An estimate from a few visits can look better than the best move, and the best point after a pass loses points |
| A new question, a hint or a comparison opens a folded chat | The answer would come where nobody sees it. Everything else leaves it folded, and a mark at its sign says when the app waits for the user |
| The chat is folded with ⌥⌘B | ⌘B folds the explorer, and editors use the same pair |
| A taken stone fades out because it was in atari before | The window only knows what it draws now, and asks the library to fade out what goes. Which stones are in atari, `core` says. A stone in atari fades out too when it goes for another reason, as when an earlier move is shown. That is no harm, and all other stones go at once |
| The setting for reduced motion is read with `defaults`, again whenever its file has changed | `ui` 0.0.28 has no question for it, and a program of the system every second would be a waste |
| The program sets the cursor at the edge of a pane | A view of `ui` cannot name a cursor of its own. Tests see that the window knows the edge, not the cursor |
| The page with the records is grouped by day and can be narrowed to a kind; the explorer stays grouped by kind | The user asked for both orders on 2027-01-02. Sorted by another column than the day there are no groups |
| Pictures of records are read while the list is shown, a few in each round | Reading all records at the start would take longer with every game. A column for them would have to be filled for old games anyway |
| Lessons and a recommended order: lessons, problems, a game | The user asked for both on 2027-01-02, in the order of most textbooks. Introductory books begin with liberties, capture, forbidden points, connecting, ladder, net, ko and two eyes; snapback, races, seki and eye space follow |
| First 22 lessons: 12, 6, 3 and 1 by level | Beginners need the ideas most. Throw-in, bent four in the corner and shortage of liberties have no lesson of their own yet |
| The first side of the explorer is a curriculum: levels with their ranks, lessons by subject, and the problems of the level as one step | The user gave the order on 2027-01-02: rules, reading, shape and basic joseki, opening and attack, endgame and classics. The ranks stay those of the spec (17–10 kyu is elementary), the user's list had rounder ones |
| The opening comes before joseki within a level | The user's list names both orders. The first joseki makes no sense before one knows why corners come first |
| Lessons about the whole board are recommended after the problems of their level | Reading is the base of everything in the user's list, and joseki come late |
| 15 more lessons, 37 in all: 12, 11, 8 and 6 by level | One or two for each subject that had none. No free text about joseki or openings was found, so words and choice are our own; moves are facts, and KataGo checked them |
| Classics come from the 1912 print of *Gokyo Shumyo* in the National Diet Library, 10 problems | Of the four classics the user named it is the easiest, the scan has answers and is marked public domain. Collections on the web name no licence ([problems](problems.md#classics)) |
| The problems in the curriculum count every clean solution, the list of problems only those that a person has reviewed | The curriculum says what comes next, like the steps of the home page, and agrees with the ticks in the list. The list leaves out what was solved before the review, so the two can differ |
| Classics are lessons that show the answer, not graded problems | The solver proves none of them, because their areas are open. KataGo's opinion is no verdict (spec, section 4) |
| A lesson is an SGF with a branch for each page | The same reader, rights and review as for problems, and any Go editor opens it |
| Exercises are worked out by the solver, which has a second search for the open board | The solver of closed areas cannot see a ladder or a net. The search finds forced captures only |
| The step that is recommended has the strongest button of the home page; "Solve" and "New game" are ordinary ones | There is one such button for each screen |
| Lessons are not in the statistics | They explain. The number that shows learning is about problems solved on a later day |
| KataGo stays in the app, also now that it is measured at the first start | The user spoke of a download before the measuring on 2027-01-02. With KataGo inside there is nothing to wait for, and rule 1 wants a game without a network. A small app that downloads 98 MB would be possible later |
| An imported problem is graded by its file, and the app gets no solver | The spec allows only reviewed variations to grade; for an own problem the user's file takes that place. The solver knows closed areas only and would refuse most files. The app would need a new dependency for it |
| Files without moves are refused | KataGo's opinion is no verdict (spec, section 4), so there would be nothing to grade with |
| `RIGHT` in comments, words in four languages and `BM` mark lines; else only the main line solves | goproblems.com and most collections use the first, books turned into SGF the last. Side lines without a mark are left out, because they can be either. A word counts only at the start of a comment: "the correct move is B19" stands in lines that fail |
| Own problems are in the database and apart from those of the app | They need no folder that the user could break, and no count of a level changes. The user gives the level because nothing else may |
| The benchmark runs with 100 visits on 3 positions and for searches of one second | That is how the app searches. The answer came after 10 seconds, and after 24 with the usual numbers of KataGo |
| KataGo is measured beside the one that plays, which then starts anew with the result | The user can play at once. Starting first and measuring before the first game would keep them waiting |
| Program and network are chosen apart | Most people have one program and several networks. Either can be combined with the one in the app |
| The sizes of letters are 1, 1.12 and 1.25 times the usual one. Letters on the board follow the board | With more, names of buttons no longer fit in the smallest window |
| A question copied from its field has ↵ where its lines end | The window library has no order to copy a text, and its field keeps one line. Pasted back into the question it is lines again |
| `app` hands over estimates as values, and the window writes them in words | "W+2.7" in a sentence is read by people who know Go programs only. In the prompt the short form stays |
| The keys of the window are in `keys_of`; names of controls, the finder and screen readers read them there. ⌘W closes the tab and never the window | One place, so that no list is wrong. With a page in front ⌘W does nothing, because a page cannot be closed |
| An own delay for names of controls, not the one of `ui.kit` | It needs one message and no new dependency |
| The chance to win and the first sight of the network are shown and sent to the LLM beside the lead | The user decided it on 2027-01-02. In problems none of the three is used: the spec forbids judging a local goal by the whole board |
| The 19×19 game against KataGo is in every release, from the first demo on | The user decided it on 2027-01-02 |
| Korean and Chinese rules are both supported | The user decided it on 2027-01-02, which replaces "Chinese rules only" of the first spec |
| Research inside a problem uses Chinese rules | Playing out a refutation inside territory must not cost points. Results that depend on the rules are not among the first graded problems |
| A subagent only for the adversarial review | The user decided it on 2027-01-02. matron's scout for Blood became a skill of the main session |
| Grok reviews when Codex fails, for whatever reason | The user decided it on 2027-01-02. killerwhale does it only for the usage limit |
| Structure of the workflow from matron, document sync from killerwhale | The user asked for the same structure. matron is the other Blood project; its document check only reminds, killerwhale's fails |
| One workspace member per part, with `caps` and `deps` | The compiler then enforces the architecture, tried with 0.0.28 on 2027-01-02. Layers inside one package could only be searched for as text |
| All documents and comments are English, also the spec | The user decided it on 2027-01-02. `docs/spec.md` translates the Korean v0.1 and is the only original now |
| The app supports English, Chinese, Korean and Japanese | The user decided it on 2027-01-02 |
| Texts are Blood code with one closed type, not data files | A missing translation is then a compile error |
| Compiler 0.0.28, pinned in `workspace.blood` | Installed here and used by matron, with a verified installer. 0.0.30 is out since 2027-01-01; moving is a change of its own (skill `blood-upgrade`) |
| CI on macOS only | The first target. The window needs frameworks of macOS |
