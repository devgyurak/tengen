#!/usr/bin/env bash
# Installs the Blood compiler that workspace.blood pins, next to any other version (about 250 MB in ~/.blood).
# It changes neither PATH nor the version other projects use.
set -euo pipefail

# SHA-256 of tools/install/install.sh at the pinned tag. The installer itself verifies the archive.
installer_sha256=29e42b571c5a519500dd65a94a285d20ade25f9a953f78c935f139309b526251

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
if dir="$("$root/scripts/blood" --toolchain-dir 2>/dev/null)"; then echo "Already installed: $dir"; exit 0; fi
unset TENGEN_BLOOD_DIR
version="$(sed -nE 's/^[[:space:]]*toolchain:[[:space:]]*"([0-9.]+)".*/\1/p' "$root/workspace.blood")"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -fsSL --retry 2 "https://raw.githubusercontent.com/anomalyco/blood/v$version/tools/install/install.sh" -o "$tmp/install.sh"
actual="$( { sha256sum "$tmp/install.sh" 2>/dev/null || shasum -a 256 "$tmp/install.sh"; } | cut -d' ' -f1)"
if [ "$actual" != "$installer_sha256" ]; then
  echo "The installer of Blood $version has SHA-256 $actual, not the expected one. Read it, then update installer_sha256." >&2
  exit 1
fi
sh "$tmp/install.sh" --version "$version" --no-default
"$root/scripts/blood" --version
