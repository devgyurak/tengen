#!/usr/bin/env python3
"""The architecture guard: which package may use what (docs/architecture.md#packages).

    python3 scripts/agentic/architecture.py

The Blood compiler refuses a reference to a package that `package.blood` does not list, and a host capability that
`caps` does not grant. So this guard checks the manifests, and the few things the compiler lets through:
a file that takes the namespace of another package, and `needs { std.sys.Fs }` in a package without capabilities.

A new package, dependency or capability needs its line in PACKAGES, the same row in docs/architecture.md, and the reason
in docs/decisions.md.
"""

import re
import sys
from dataclasses import dataclass
from pathlib import Path

from common import ROOT, files

# A layer uses these layers. Adapters do not know each other: the use cases in app/ connect them through its services.
LAYERS = {
    "core": {"core"},
    "app": {"core", "app"},
    "adapter": {"core", "app"},
    "bin": {"core", "app", "adapter"},
    "tool": {"core"},  # For development. Nothing of the app depends on it.
}
# What the inner layers may not touch. Time and chance come in through a service, so that tests can fix them.
HOST = {
    "core": re.compile(r"(?<![\w.])std\s*\.\s*(?:sys|os|tasks|perf)\b(?:\s*\.\s*\w+)?"),
    "app": re.compile(r"(?<![\w.])std\s*\.\s*(?:(?:os|tasks|perf)\b(?:\s*\.\s*\w+)?|sys\b(?!\s*\.\s*(?:Clock|Random)\b)(?:\s*\.\s*\w+)?)"),
}


@dataclass(frozen=True)
class Package:
    name: str
    layer: str
    caps: frozenset = frozenset()  # The most it may declare.
    blood: frozenset = frozenset()  # Packages of Blood it may depend on.


def package(name, layer, caps=(), blood=()):
    return Package(name, layer, frozenset(caps), frozenset(blood))


# The folder below packages/ and what belongs to it.
PACKAGES = {
    "core": package("tengen.core", "core"),
    "app": package("tengen.app", "app"),
    "engine": package("tengen.engine", "adapter", caps=["Clock", "Env", "Fs", "Process"]),
    "coach": package("tengen.coach", "adapter", caps=["Clock", "Env", "Fs", "Process"]),
    "store": package("tengen.store", "adapter", caps=["Clock", "Env", "Fs", "Random", "Stdio"], blood=["sql", "sql.sqlite", "ui.desktop"]),
    "gui": package("tengen.gui", "adapter", caps=["Clock", "Env", "Fs", "Process", "Scheduler", "Stdio"], blood=["ui", "ui.app", "ui.tokens"]),
    "tengen": package("tengen", "bin", caps=["Clock", "Env", "Fs", "Process", "Random", "Scheduler", "Stdio"], blood=["sql", "sql.sqlite", "ui", "ui.app", "ui.desktop"]),
    "solver": package("tengen.solver", "tool", caps=["Env", "Fs", "Stdio"]),
}
MEMBERS = ["packages/*"]
# What packages of Blood may pass on to packages they use themselves: the `grants` of workspace.blood, field by field as
# they are written there, for example {"via": ["http", "schedule"], "source": "Blood", "caps": ["Clock"]}.
GRANTS = [
    {"via": ["sql.sqlite", "bsqlite"], "source": "Blood", "caps": ["Clock", "Fs", "Random", "Stdio"]},
]
DOC_ROW = re.compile(r"^\| `packages/(\w+)/` \| `([\w.]+)` \| (\w+) \| ([^|]*) \| ([^|]*) \|", re.M)


# ---------------------------------------------------------------- reading Blood

RAW = re.compile(r'(?<!\w)r(#*)"')
CHARACTER = re.compile(r"'(?:\\(?:u\{[0-9a-fA-F]+\}|x[0-9a-fA-F]{2}|.)|[^'\\\n])'")


def kinds(text):
    """One letter per character: c for code, s for a string or character literal, / for a comment. Interpolations are code."""
    out, end = ["c"] * len(text), len(text)

    def mark(start, stop, kind):
        out[start:stop] = kind * (min(stop, end) - start)
        return stop

    def code(i, nested):
        depth = 0
        while i < end:
            if text.startswith("//", i):
                stop = text.find("\n", i)
                i = mark(i, end if stop < 0 else stop, "/")
            elif m := RAW.match(text, i):
                stop = text.find('"' + m.group(1), m.end())
                i = mark(i, end if stop < 0 else stop + 1 + len(m.group(1)), "s")
            elif text[i] == '"':
                quote = '"""' if text.startswith('"""', i) else '"'
                i = string(mark(i, i + len(quote), "s"), quote)
            elif m := CHARACTER.match(text, i):
                i = mark(i, m.end(), "s")
            elif nested and text[i] == "}" and not depth:
                return mark(i, i + 1, "s")
            else:
                depth += {"{": 1, "}": -1}.get(text[i], 0)
                i += 1
        return i

    def string(i, quote):
        while i < end:
            if text.startswith(quote, i):
                return mark(i, i + len(quote), "s")
            if text[i] == "\\":
                i = mark(i, i + 2, "s")
            elif text.startswith("${", i):
                i = code(mark(i, i + 2, "s"), True)
            elif m := re.compile(r"\$[A-Za-z_][\w.]*").match(text, i):
                mark(i, i + 1, "s")
                i = m.end()
            else:
                i = mark(i, i + 1, "s")
        return i

    code(0, False)
    return out


def view(text, keep):
    """The text with everything but the kinds in `keep` blanked out, so that all positions and lines stay the same."""
    return "".join(ch if kind in keep or ch == "\n" else " " for ch, kind in zip(text, kinds(text)))


def code_only(text):
    """No comments and no strings. `r#sys` is another spelling of `sys`."""
    return re.sub(r"(?<!\w)r#(?=[A-Za-z_])", "  ", view(text, "c"))


TOKEN = re.compile(r'\s*(?:("(?:[^"\\\n]|\\.)*")|(\w+)|([.{}\[\]:,]))')


def read_manifest(text):
    """package.blood and workspace.blood as dicts and lists. `.Clock` becomes "Clock", `Dep { .. }` a dict."""
    text = view(text, "cs").strip()
    tokens, at = [], 0
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise ValueError(f"cannot read {text[at:at + 40]!r}")
        tokens.append(m.group(1) or m.group(2) or m.group(3))
        at = m.end()
    tokens.append("")

    def take(expected=None):
        token = tokens.pop(0)
        if not token and expected != "":
            raise ValueError("the file ends too early")
        if expected and token != expected:
            raise ValueError(f"expected {expected!r}, found {token!r}")
        return token

    def value():
        token = take()
        if token == "[":
            items = []
            while tokens[0] != "]":
                items.append(value())
                if tokens[0] == ",":
                    take()
            take("]")
            return items
        if token.startswith('"'):
            return token[1:-1]
        if token == "." and tokens[0] != "{":
            token = take()
        if tokens[0] == "{":
            take("{")
            fields = {}
            while tokens[0] != "}":
                key = take()
                take(":")
                if key in fields:
                    raise ValueError(f"{key} is given twice")
                fields[key] = value()
                if tokens[0] == ",":
                    take()
            take("}")
            return fields
        if not re.fullmatch(r"\w+", token):
            raise ValueError(f"unexpected {token!r}")
        return token

    result = value()
    take("")
    return result


# ---------------------------------------------------------------- the rules

PACKAGE_FIELDS = {"name", "version", "entry", "caps", "test_caps", "deps", "test_deps", "ffi"}
DEP_FIELDS = {"name", "source", "caps", "allow_ffi", "allow_callbacks"}
TEST_PACKAGES = {"verify"}  # Packages of Blood that the tests of every package may use.


def check_manifest(name, manifest, own):
    """Only known fields pass: others can hide files from the compiler (`unloaded`, `src`, `batches`) or widen access."""
    problems = [f"{name}: the field `{f}` is not allowed; it may hide files or widen access" for f in sorted(manifest.keys() - PACKAGE_FIELDS)]
    if manifest.get("name") != own.name:
        problems.append(f'{name}: the package of this folder is named "{own.name}"')
    if "caps" not in manifest:
        problems.append(f"{name}: write `caps`, also when it is []; without it the package may use everything")
    for field in ("caps", "test_caps"):
        problems += [f"{name}: the capability .{cap} in `{field}` does not belong to {own.name}" for cap in sorted(set(manifest.get(field, [])) - own.caps)]
    inner = own.layer in ("core", "app")
    if inner and "ffi" in manifest:
        problems.append(f"{name}: no foreign code in the layer {own.layer}: ffi")
    folders = {p.name: folder for folder, p in PACKAGES.items()}
    for field in ("deps", "test_deps"):
        for dep in manifest.get(field, []):
            target, source = dep.get("name", "?"), dep.get("source")
            problems += [f"{name}: the field `{f}` of {target} is not allowed" for f in sorted(dep.keys() - DEP_FIELDS)]
            if inner:
                problems += [f"{name}: no foreign code in the layer {own.layer}: {f} of {target}" for f in ("allow_ffi", "allow_callbacks") if f in dep]
            if target in folders:
                layer = PACKAGES[folders[target]].layer
                if layer not in LAYERS[own.layer]:
                    problems.append(f"{name}: {own.name} ({own.layer}) may not use {target} ({layer})")
                if source not in (None, {"path": f"../{folders[target]}"}):
                    problems.append(f'{name}: take {target} from this repository: `source: .Path {{ path: "../{folders[target]}" }}`')
            elif source != "Blood":
                problems.append(f"{name}: {target} is neither a package of this repository nor one of Blood")
            elif target not in own.blood and not (field == "test_deps" and target in TEST_PACKAGES):
                problems.append(f"{name}: {own.name} may not use the package {target} of Blood")
    return problems


def owner(namespace):
    """The package a namespace belongs to: the longest name that is a prefix of it."""
    names = [p.name for p in PACKAGES.values() if (namespace + ".").startswith(p.name + ".")]
    return max(names, key=len, default=None)


def check_source(name, text, own):
    problems, code = [], code_only(text)

    def at(m):
        return f"{name}:{code.count(chr(10), 0, m.start()) + 1}"

    # Blood allows spaces and line breaks around the dots.
    namespaces = [(m, "".join(m.group(1).split())) for m in re.finditer(r"(?<![\w.])namespace\s+(\w+(?:\s*\.\s*\w+)*)", code)]
    if not namespaces:
        problems.append(f"{name}: start the file with `namespace {own.name}`")
    problems += [f"{at(m)}: the namespace {given} does not belong to {own.name}" for m, given in namespaces if owner(given) != own.name]
    if own.layer in HOST:  # Tests as well: what an inner layer needs from outside, its tests replace with a fake.
        for m in HOST[own.layer].finditer(code):
            used = "".join(m.group(0).split())
            problems.append(f"{at(m)}: the layer {own.layer} does not touch the host ({used}); declare a service in packages/app/ and implement it in an adapter")
    return problems


def check(root=ROOT, names=None):
    names = files(root) if names is None else names
    problems, folders = [], {}

    def read(name):
        try:
            return read_manifest(Path(root, name).read_text(encoding="utf-8"))
        except ValueError as e:
            problems.append(f"{name}: {e}")

    workspace = read("workspace.blood")
    if workspace is not None and workspace.get("members") != MEMBERS:
        problems.append(f"workspace.blood: members must be {MEMBERS}, so that every package is checked")
    problems += [f"workspace.blood: the field `{f}` is not allowed" for f in sorted((workspace or {}).keys() - {"members", "toolchain", "grants"})]
    for grant in (workspace or {}).get("grants", []):
        if grant not in GRANTS:
            problems.append(f"workspace.blood: the grant via {grant.get('via')} is not in GRANTS of scripts/agentic/architecture.py")
    for name in (n for n in names if n.endswith(".blood") and n != "workspace.blood"):
        parts = name.split("/")
        if parts[0] != "packages" or len(parts) < 3:
            problems.append(f"{name}: Blood code belongs to a package in packages/")
        elif parts[1] not in PACKAGES:
            problems.append(f"{name}: packages/{parts[1]}/ has no line in scripts/agentic/architecture.py")
        else:
            folders.setdefault(parts[1], []).append(name)
    for folder, found in folders.items():
        own, manifest = PACKAGES[folder], f"packages/{folder}/package.blood"
        if manifest not in found:
            problems.append(f"{manifest} is missing, so the compiler does not see this folder")
        elif (data := read(manifest)) is not None:
            problems += check_manifest(manifest, data, own)
        for name in found:
            if name == manifest:
                continue
            if name.endswith("/package.blood"):
                problems.append(f"{name}: a package inside a package is not checked")
            else:
                problems += check_source(name, Path(root, name).read_text(encoding="utf-8"), own)
    documented = {m.group(1): (m.group(2), m.group(3), *(frozenset(re.findall(r"[\w.]+", m.group(i))) for i in (4, 5))) for m in DOC_ROW.finditer(Path(root, "docs/architecture.md").read_text(encoding="utf-8"))}
    for folder in sorted(documented.keys() | PACKAGES.keys()):
        own = PACKAGES.get(folder)
        if documented.get(folder) != (own and (own.name, own.layer, own.caps, own.blood)):
            problems.append(f"docs/architecture.md: the row of `packages/{folder}/` and scripts/agentic/architecture.py differ")
    return problems


if __name__ == "__main__":
    found = check()
    print("\n".join(found) or "Architecture OK")
    sys.exit(1 if found else 0)
