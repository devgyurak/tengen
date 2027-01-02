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
| First LLM provider (**changed**: nothing was proposed) | Claude API of Anthropic | One provider is enough for the first version |
| Use cases exchange data with adapters | `app` takes actions and events and returns requests, all plain values. The main loop hands requests to the adapters and brings their answers back | A late, double or missing answer is then one line of a test. Services would need a fake for each of them |
| Problem files | One SGF per problem, with properties of our own for what SGF does not know | Reviewers can open and check them in any Go editor, and the core reads SGF anyway |
| Explanations that name a technique | Only ko, ladder and snapback, and only when the core finds them in the variation. Net, false eye and seki are always left out | Nothing in the app can prove those three yet, and the spec says to show only the refutation then |
| Life and death in an explanation | No sentence of the LLM says it. The screen shows the result of a variation from the reviewed tree | A review showed that an explanation could contradict the tree next to it |
| When a failed problem counts as solved | Only after a clean solution on a later day. Taking a move back counts as help, because the reviewed answer was visible | The number that shows learning must not grow by copying |
| Packages: `ui.desktop` for the store, `curl` for the coach | `ui.desktop` of Blood has the keychain and the file dialogs, so no foreign code of our own is needed. `http` and the capability for the network are gone from the table | See "Way to the LLM API" |
| `bsqlite` gets `Clock`, `Fs`, `Random` and `Stdio` through `sql.sqlite` (`grants` in `workspace.blood`) | It is the implementation of SQLite in Blood that `sql.sqlite` consists of | Without it there is no database file |
| Problems that only a machine has checked | They can be solved and come back for practice, with a mark on the screen. Their results are stored as not reviewed and count in no statistics. Releases leave such problems out | The spec wants a person behind every grade. Without this the app could not be tried before the review |
| Hiding the API key while it is typed | The letters have the color of the field and a counter shows how many there are | `ui` 0.0.28 has no field for secrets. The text is still in the memory of the field until it is saved |
| Dark theme | Not in the first version | The board and the marks on it need their own check of contrast in a second theme |
| A game that goes on after two passes | The record notes it (`TGPO`), so that it does not open in the count again. `TGDD` notes that the players counted other stones as dead than KataGo | SGF has nothing for either |

## Made

| Decision | Reason |
| --- | --- |
| Problems are sorted by difficulty | The user decided it on 2027-01-02 |
| Four levels: introductory, elementary, intermediate, advanced, by the criteria in the spec | The user agreed on 2027-01-02 |
| Chinese rules with 7.5 are offered first, whatever the language of the app; then the last choice of the user | The user decided it on 2027-01-02 |
| Big features are pushed to `develop` directly after their review | The user asked for it on 2027-01-02, for building the first version |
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
