# Decisions

What the [spec](spec.md) does not decide. The user can overturn any row.

## Open, for the user

| Question | Recommended | Matters from |
| --- | --- | --- |
| Number, names and criteria of the difficulty levels | Four levels by reading depth, as written in the spec. The user asked for levels; the details are a proposal | The first problem |
| Distribution of the 30 and 100 problems over the levels | 8/10/8/4 and 25/30/30/15 | Phase 1 |
| Dead stones after two passes against KataGo | KataGo's ownership estimate proposes them, the user confirms or corrects. If the user calls stones dead that KataGo holds alive, the dispute is played out in a branch and the game is counted from the position before it, so that proving a capture costs nothing by Korean rules. The spec says play resumes; this would make that precise | The first count in `core` |
| Handicap games | Not in the first version. A record with handicap opens for review, and its bonus is counted by its rules | The first SGF that is opened |
| Rules and komi offered first | Korean rules with 6.5 when the app is in Korean, otherwise Chinese rules with 7.5; then the last choice of the user | The first game screen |
| A long cycle such as triple ko by Korean rules | End the game without a result, after asking the user. The core needs a third outcome besides win and loss | The first move of `core` |
| Simplified or Traditional Chinese | Simplified first. Traditional is a fifth set of texts, not a conversion | The first text on a screen |
| Ko rule of "Chinese rules" in core and engine | Positional superko (`chinese-ogs`): it also ends triple ko, and a game can never repeat forever. KataGo's `chinese` has simple ko only | The first move of `core` |
| How users get KataGo and its network | Download on first start with a fixed version and checksum. The networks are large and have a license of their own | Phase 0 |
| Strength of KataGo in a game | One fixed number of visits first. A choice of strength is close to "games by rank", which the spec leaves for later | Phase 1 |
| TLS for the LLM API | The network API of the system. Blood's own TLS is unaudited at 0.0.28 | Phase 0 |
| First LLM provider | Not proposed yet | Phase 0 |

## Made

| Decision | Reason |
| --- | --- |
| Problems are sorted by difficulty | The user decided it on 2027-01-02 |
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
