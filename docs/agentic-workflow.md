# Agentic workflow

Claude Code, Codex and opencode follow the same instructions, the same hook program and the same gate. The structure is that of matron, with the document sync of killerwhale.

## Where things are

| Content | Source | Claude Code | Codex | opencode |
| --- | --- | --- | --- | --- |
| Instructions | `AGENTS.md` | through `CLAUDE.md` | directly | directly |
| Skills | `.agents/skills/` | `.claude/skills/` (generated) | directly | directly |
| Rules by path | `.agents/rules/` | edit hook | edit hook | edit hook |
| Subagent | `.agents/subagents/` | `.claude/agents/` (generated) | `.codex/agents/` (generated) | `.opencode/agents/` (generated) |
| Hooks | `scripts/agentic/hook.py` | `.claude/settings.json` | `.codex/hooks.json` | `.opencode/plugins/tengen.js` |
| Subagent limits | `scripts/agentic/guard.py` | asks the user | refuses; threads limited in `.codex/config.toml` | `opencode.jsonc` asks the user |

`gen_agents.py` writes the generated files and the gate compares them.

The skills `feature`, `blood`, `doc-sync`, `adversarial-review` and `blood-upgrade` are about the code. `problems` is about the content: it leads from research to a solved file, and stops where a person has to review it.

## First use

1. `scripts/setup_blood.sh`. Needs Python 3.11 or later, git 2.38 or later, curl, clang, and Node for the tests of the opencode plugin.
2. `pre-commit install`, which installs the hooks for `pre-commit` and `commit-msg`.
3. Claude Code: accept the trust question for the folder. Codex: trust the project, then review and trust the hooks with `/hooks`; Codex asks again whenever `.codex/hooks.json` changes. opencode: nothing; it loads the plugin by itself.

Without the trust in Codex no hook runs there. The commit hooks and CI still apply.

## Hooks

`hook.py <tool> <event>` reads and writes the JSON format of Claude Code and Codex. The opencode plugin translates.

| Event | What it does |
| --- | --- |
| `start` | Records the state of all files, so the gate later knows what this session changed. Says when the compiler or the commit hooks are missing |
| `guard` | Before a tool runs. Refuses secrets and the keychain, destructive git commands, deleting the repository, ending processes by name, bypassing or removing commit hooks, and edits of generated files; limits subagents |
| `edit` | After an edit or a shell command that changed files. Delivers the rules for that path once per session, and reports what the architecture guard, `blood check` and the test rules find |
| `stop` | The gate. Runs the groups of `checks.py` whose files this session changed and that have not passed in this state. On failure the agent continues with the output |

The gate gives up after the same failure three times in a row or eight failures in total, and asks the agent to tell the user. The commit hooks and CI still refuse the change.

The guard catches accidents. It reads command lines, not what programs do, so it is not a security boundary. A hook that crashes reports itself and lets the tool continue; if the gate crashes, the agent is held once and told to report it.

In opencode a rule comes once per session, also after a compaction; the other two tools deliver it again then.

The guard keeps agents from the content of secret files. Their names are no secret, so `Glob` is not checked.

State is in `.git/agentic/`. Deleting that folder is safe; recorded acks are lost with it.

## Gate

`python3 scripts/agentic/checks.py` has six groups, which run side by side. The Stop hook, pre-commit and CI all use it. pre-commit checks a copy that holds exactly what the commit would contain, and runs only the groups that its changes touch, deleted files included (`--staged`).

| Group | Fails when |
| --- | --- |
| `static` | A generated file differs from its source, a link or anchor in a document is broken, text is not in English (exceptions: `.agents/rules/docs.md`), text of the app is outside its [folder](architecture.md#languages), a file may hold secrets and is not ignored, or a test breaks the rules for names, parts and `@skip` |
| `architecture` | A package uses what its layer may not use. See [architecture](architecture.md#the-guard) |
| `docs` | A document was left behind. See [doc sync](#doc-sync) |
| `blood` | `blood check`, `lint` or `test` fails, a test is skipped, or fewer tests ran than the files hold |
| `problems` | The solver disagrees with a file in `content/problems/` or `content/lessons/`, a level lacks problems to live or to kill or a lesson, or a problem or lesson has another position, other moves or another level without a new version. See [problems](problems.md) |
| `selftest` | The tests of hooks, guard, checks or the opencode plugin fail, or were skipped because the compiler is missing |

Without Blood code the group `blood` has only an empty workspace to check.

### Tests with KataGo

They carry `@tag("live_katago")`, which only `packages/engine/` and `packages/tengen/` may use. The gate leaves them out, because they need an installed engine and its network, and says how many there are. Run them with `scripts/blood test --tag live_katago --timeout=300`: loading the network alone can take longer than the usual limit of 30 seconds. CI does not run them: the engine and its network are large downloads.

## Doc sync

`scripts/agentic/doc_sync.py` with `docs/doc-map.toml`. The skill `doc-sync` says how to resolve a finding.

- **Map**: when a file changes, the documents of its rules change too, or an ack says why they are still true. A watched file without a rule fails, so a new package cannot stay undocumented.
- **Ack**: `doc_sync.py ack <doc> --reason "..."` for uncommitted work. It ends when one of the files changes again. In a commit it is the trailer `Docs-Ack: <doc>: <reason>`.
- **Markers**: a number or name in a document is compared with the Blood source.

| When | What is checked |
| --- | --- |
| Stop hook, `checks.py docs` | Uncommitted work, and the commits since the first of `origin/develop`, `origin/main`, `develop`, `main` that exists. Where that is the current commit, or none exists, the last commit |
| `commit-msg` hook | What is staged, with the trailers of the message. A merge answers only for what it changes beyond its two sides, and needs the document or trailer for that in the merge itself. git does not tell the hook about `--amend`, so a trailer lost that way is found by the Stop hook and CI |
| CI | All commits of a pull request, and the commits of a push to `develop` or `main`, for the first push the whole history. A document or trailer counts for its own commit and the ones before it |

With a squash merge, keep the trailers in the last paragraph of the message.

## CI

`.github/workflows/ci.yml` runs the gate on macOS for pull requests and for pushes to `develop` and `main`, and doc sync over the new commits.

## Subagent

The main session does the work. A subagent starts without the context, and its report drops details, so there is only one, where that separation is the point: `adversarial-reviewer` must not know what the author thinks. Research on Blood, tests and docs stay in the main session. To add another, write here what cannot be had without it, and ask the user.

Any other subagent is a question to the user in Claude Code and opencode, and is refused in Codex, whose hooks cannot ask. `TENGEN_ALLOW_SUBAGENTS=1` in the environment of Claude Code or Codex lifts the limit for one session.

## Reviews

`review.py <claude|codex|opencode|grok> [BASE]` commits the working tree to a temporary object, without touching branch, index or files, clones it into a temporary folder, and runs the other CLI there. The reviewer gets the diff range and its instructions, nothing else. Reports are kept in `.git/agentic/reviews/`. Output without a verdict line is a failed review.

When `codex` fails for any reason (not installed, usage limit, time limit, no verdict), `grok` reviews the same snapshot in a fresh copy. The last line of the report names the reviewer. Grok is only a reviewer here; it has no hooks or generated files of its own.

| Reviewer | Confinement |
| --- | --- |
| `claude` | Read, Grep, Glob and Bash in its own sandbox; only project settings |
| `codex` | `--sandbox workspace-write` on the copy |
| `grok` | The profile `tengen-review` in `.grok/sandbox.toml`: writes only to temporary folders and `~/.grok`, no reading of the files that the profile lists, such as `.env`, private keys and the sign-in of other tools. Grok does not start without the profile |
| `opencode` | The copy only. opencode has no system sandbox, so its commands can reach other files |

`TENGEN_REVIEW=1` marks the reviewer process, which switches the Stop hook off there. The skill `adversarial-review` says when one reviewer is enough.
