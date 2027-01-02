# AGENTS.md — Tengen

Tengen is a desktop app for learning Go, written in [Blood](https://github.com/anomalyco/blood). Users solve life-and-death problems by difficulty and play 19×19 games against a local KataGo; when they ask why a move fails, they play it out on the same board. This file is the canonical instruction file for Claude Code, Codex and opencode.

## Read first

- What to build, in which phase, and why: `docs/spec.md`
- Packages, layers and the promises between them: `docs/architecture.md`
- Decisions made on the way, and those still open: `docs/decisions.md`
- How hooks, gate, doc sync and reviews work in each tool: `docs/agentic-workflow.md`

The user owns the spec. Ask before departing from it. When something smaller needs deciding, take the option you recommend, record it with its reason in `docs/decisions.md`, and report it at the end.

## Commands

```bash
scripts/setup_blood.sh                       # install the pinned compiler (once, about 250 MB)
scripts/blood check | lint | test            # always this wrapper, never a `blood` from PATH
scripts/blood test -k "<part of a name>"     # only these tests while fixing
scripts/blood guide <topic>                  # language and library reference
scripts/problems                             # solve, draw and check problems and lessons (skill `problems`)
python3 scripts/agentic/checks.py            # the whole gate; or some of: static architecture docs blood selftest
python3 scripts/agentic/architecture.py      # only the architecture guard
python3 scripts/agentic/doc_sync.py check    # only doc sync; `related <file>` names the documents of a file
python3 scripts/agentic/review.py codex      # adversarial review by another CLI (claude, codex, opencode, grok); grok takes over when codex fails
python3 scripts/agentic/gen_agents.py        # after editing .agents/subagents/ or .agents/skills/
```

## Absolute rules

1. **The 19×19 game against the local KataGo is in every release**, by Korean and by Chinese rules, without API key or network. Do not cut, postpone or hide it behind another feature.
2. **Every problem has a difficulty level**, given by a human reviewer. Never derive it from KataGo or an LLM.
3. **Layers**: core ← app ← adapter ← bin, one package each (`docs/architecture.md#packages`). Do not widen `architecture.py` to get a change through; a new dependency or capability is a decision.
4. **KataGo calculates, the LLM explains, the core checks.** No move, coordinate or number from an LLM reaches the board or the text unless it comes from an analysis and the core has played it.
5. **The main line belongs to the user.** Explanations and experiments change only a research branch, and a late answer never changes another position.
6. **No false verdicts.** Only reviewed variations grade a problem. Timeouts and unclear local results are not failures.
7. **Doc sync**: change the documents that `docs/doc-map.toml` names in the same change. `ack` only when they are still true.
8. **Do not guess Blood.** It is younger than your training data and changes almost daily. Look it up (skill `blood`) and let the compiler confirm it.
9. **Do not bypass verification**: no `--no-verify`, no `@skip`, no weakened test or check.
10. **Leave the user's computer alone**: tests use temporary folders, never the app's real data, the keychain or a KataGo that the user runs. End only processes you started.
11. **Secrets**: do not read or print `.env`, keys or credentials. API keys appear in no log, test or error message.
12. **The app speaks English, Chinese, Korean and Japanese.** No text for users outside `packages/gui/src/text/` and problem data, and never in fewer than four languages.
13. **Documents and comments are English**, also the spec, commit messages and log messages. Talk to the user in the language the user uses.

## Rules by path

Read the rule before you edit. In all three tools the edit hook also puts it into the context after the first matching edit.

| Editing | Rule |
| --- | --- |
| `**/*.blood` | `.agents/rules/blood.md` |
| `packages/core/**`, `packages/app/**` | `.agents/rules/go.md` |
| `packages/{engine,coach,store,gui}/**` | `.agents/rules/adapters.md` |
| `packages/gui/**`, `packages/coach/**`, `content/**` | `.agents/rules/languages.md` |
| `content/**` | `.agents/rules/problems.md` |
| `**/*_tests.blood` | `.agents/rules/testing.md` |
| `**/*.md` | `.agents/rules/docs.md` |

## Workflow

| Skill | When |
| --- | --- |
| `feature` | Any feature, bug fix or refactoring |
| `blood` | Any doubt about Blood syntax, types or its packages |
| `doc-sync` | The gate reports a document, or a package is added |
| `adversarial-review` | Before finishing a change to code, hooks or checks |
| `problems` | Researching, designing and checking life-and-death problems and lessons |
| `blood-upgrade` | Moving to another compiler version |

**Work in the main session.** It has the context, so it explores, looks up Blood, implements, writes tests and updates docs itself, also when a task has several parts. The only subagent is `adversarial-reviewer`, because it needs a fresh context that does not know the author's conclusions. The guard hook stops or questions any other.

## Definition of done

- The gate passes. It runs when you stop; nobody has to start it.
- Code changes have had an adversarial review. Confirmed findings are fixed, or you report why not.
- The report says what you ran and what came out, and names what was not checked.
- Commit and push only when the user asks. Use Conventional Commits. Work on a feature branch and open its pull request against `develop`; merging, tags and releases wait for the user.
