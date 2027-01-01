---
# Generated from .agents/skills/blood/SKILL.md by scripts/agentic/gen_agents.py. Do not edit.
name: blood
description: How to establish facts about the Blood language, its standard library and its packages (ui, sql, http) at the pinned version. Use before writing a construct you have not seen working in this repository, and on a compiler error you do not understand.
---

# Blood facts

Model knowledge of Blood is missing or outdated. The installed toolchain carries the matching documentation, offline.

## Where to look, cheapest first

```bash
scripts/blood guide <topic>                       # `guide list` shows the topics: ui, effects, concurrency, ffi, ...
scripts/blood show --sig std.sys.spawn_io         # signatures; --callers, --expanded
D="$(scripts/blood --toolchain-dir)/share/skill"
grep -n 'ui.Window' "$D/pkg.sig" | cut -c1-200 | head    # packages of Blood; std.sig for the standard library
cat "$D/references/traps.md"                      # also language.md and errors.md
command ls "$D/examples"
```

`pkg.sig` and `std.sig` are megabytes. Search them and cut the lines; never read them whole.

For behavior that signatures do not show, read the source at the pinned version: `https://github.com/anomalyco/blood/tree/v<version>/pkg`. Not `HEAD`, which is ahead of the pin. For a question that spans many files, narrow it to one precise question first and stop when it is answered; there is no subagent for this.

## Confirm

A fact counts once the compiler accepted it. For a construct that carries a design, compile a minimal package in a temporary folder:

```bash
d="$(mktemp -d "${TMPDIR:-/tmp}/tengen.XXXXXX")" && mkdir -p "$d/packages/probe/src" && cp workspace.blood "$d/"
cat > "$d/packages/probe/package.blood" <<'END'
Package {
    name: "probe"
    caps: []
}
END
# write "$d/packages/probe/src/probe.blood" (`namespace probe`), then:
(cd "$d" && b="$OLDPWD/scripts/blood" && "$b" pkg lock && "$b" check && "$b" test)
```

`ok: check` proves nothing about a file outside a package, and `test` exits with 2 when it finds no test. When the question is whether something is refused, also compile the nearest variant that is not.

Keep what is not obvious and will be needed again in `docs/architecture.md`.
