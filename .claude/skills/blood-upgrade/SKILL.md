---
# Generated from .agents/skills/blood-upgrade/SKILL.md by scripts/agentic/gen_agents.py. Do not edit.
name: blood-upgrade
description: Moves Tengen to another Blood compiler version. Use when the user asks for an upgrade or when a needed fix is only in a newer release.
---

# Blood upgrade

An upgrade is its own change. Start from a passing gate and mix in nothing else.

1. Read the release notes from the pinned version up to the target: `gh release view v<version> --repo anomalyco/blood`.
2. Set `toolchain` in `workspace.blood`. Scripts and CI read the version from there.
3. Read the new installer (`tools/install/install.sh` at the new tag), compare it with the old one, and put its SHA-256 into `scripts/setup_blood.sh`. Then run the script.
4. Read `UPGRADE.md` and `api-diff.txt` in `$(scripts/blood --toolchain-dir)/share/migrations/`. If they offer a rewrite, run `scripts/blood rewrite --to <version>` and read its diff.
5. `scripts/blood pkg lock`, then `python3 scripts/agentic/checks.py`.
6. Fix what broke. It should be in an adapter. If it reached `core` or `app`, ask whether the boundary is in the right place.
7. The self-tests in `Compiler` prove that the compiler still refuses undeclared packages and capabilities. If one fails, the architecture guard has a hole: close it before anything else.
8. Report what changed, and check the 19×19 game against KataGo once it exists.
