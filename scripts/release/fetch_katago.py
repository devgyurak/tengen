#!/usr/bin/env python3
"""Puts KataGo, its network and its libraries into build/katago/, ready to run from there and to go into the app.

    python3 scripts/release/fetch_katago.py           # download what is missing, check it, put it together
    python3 scripts/release/fetch_katago.py --check   # only say whether build/katago/ is complete

Everything comes from the bottles of Homebrew for macOS 15 on Apple silicon, with the versions and checksums below. Only
the network that imitates people by rank is not in them: it comes from the releases of KataGo.
Nothing is installed: no file outside build/ is touched. The engine then finds its libraries next to itself.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "build/downloads"
TARGET = ROOT / "build/katago"
NETWORK = "kata1-b18c384nbt-s9996604416-d4316597426.bin.gz"
NETWORK_SHA = "9d7a6afed8ff5b74894727e156f04f0cd36060a24824892008fbb6e0cba51f1d"
PEOPLE = "https://github.com/lightvector/KataGo/releases/download/v1.15.0/b18c384nbt-humanv0.bin.gz"
PEOPLE_SHA = "637746e44f0efe00ad1245a50aa9bbf0716efe364c43965ead97bd6835d84ab5"
# Name, version, checksum of the bottle, license files inside it.
BOTTLES = [
    ("katago", "1.19.0", "bde2d2ab4f8378a29f8b43225c483cb03cca9530c8a2eeb9d76aa98866734af3"),
    ("libzip", "1.12.1", "cb823dd0266ec50ea17789d93c11ef1bcdaec9c1c7f6aa6e8cc9f8e48e0da58b"),
    ("abseil", "20260817.0", "2a8221ad3915a2cc44dcfa1161703684f45cdf4553f53541b01823a9bb8ed704"),
    ("protobuf", "37.1", "0147e50c7ac70e259acc6dd342c5c8009651dda3ca7786d49bad24bb7da9ef1a"),
    ("xz", "5.8.5", "b0519a63e2489668884ccf7260a35a8357f65c72b44659ef993f424bcdd428bd"),
    ("zstd", "1.6.0", "7c49194de54641895c5c965446472552d4619e30170eb8fd9d10eef223919730"),
]
# Changing what this script does to the files makes an existing build/katago/ incomplete.
STAMP = {"layout": 5, "bottles": BOTTLES, "network": NETWORK_SHA, "people": PEOPLE_SHA}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        while block := file.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def download(name, sha):
    """The bottle, from build/downloads/ when it is there already."""
    path = CACHE / f"{name}-{sha[:12]}.tar.gz"
    if path.exists() and sha256(path) == sha:
        return path
    scope = f"https://ghcr.io/token?service=ghcr.io&scope=repository:homebrew/core/{name}:pull"
    with urllib.request.urlopen(scope, timeout=60) as answer:
        token = json.load(answer)["token"]
    request = urllib.request.Request(f"https://ghcr.io/v2/homebrew/core/{name}/blobs/sha256:{sha}")
    request.add_unredirected_header("Authorization", f"Bearer {token}")
    return fetch(name, request, path, sha)


def download_people():
    """The network that imitates people, from build/downloads/ when it is there already."""
    path = CACHE / f"human-{PEOPLE_SHA[:12]}.bin.gz"
    if path.exists() and sha256(path) == PEOPLE_SHA:
        return path
    return fetch("the network that imitates people", PEOPLE, path, PEOPLE_SHA)


def fetch(name, request, path, sha):
    """Puts a download at its path. A file with another checksum is never used."""
    CACHE.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    print(f"downloading {name}", flush=True)
    with urllib.request.urlopen(request, timeout=60) as answer, open(part, "wb") as file:
        shutil.copyfileobj(answer, file, 1 << 20)
    if sha256(part) != sha:
        part.unlink()
        sys.exit(f"{name}: the download has another checksum than the one in this script")
    part.rename(path)
    return path


def wanted(name, inner):
    """Where a file of a bottle goes, or None. Nothing is written under a name that the archive chooses."""
    last = inner.name
    if name == "katago" and inner.parts[2:] == ("bin", "katago"):
        return "katago"
    if name == "katago" and last == NETWORK:
        return NETWORK
    if len(inner.parts) == 3 and last in ("LICENSE", "COPYING", "COPYING.0BSD"):
        return f"licenses/{name}-{last}.txt"
    if name != "katago" and inner.parts[2:3] == ("lib",) and len(inner.parts) == 4 and last.endswith(".dylib"):
        return f"lib/{last}"
    return None


def unpack(name, path, into):
    """Real files only, and links between libraries of the same folder."""
    with tarfile.open(path) as archive:
        for member in archive:
            to = wanted(name, Path(member.name))
            if to is None:
                continue
            out = into / to
            out.parent.mkdir(parents=True, exist_ok=True)
            if member.isfile():
                with archive.extractfile(member) as source, open(out, "wb") as file:
                    shutil.copyfileobj(source, file)
            elif member.issym() and "/" not in member.linkname:
                out.symlink_to(member.linkname)


def run(*command):
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{' '.join(map(str, command))}\n{done.stderr}")
    return done.stdout


def libraries(path):
    """The libraries a file asks for, without those of the system."""
    lines = run("otool", "-L", path).splitlines()[1:]
    return [line.split(" (")[0].strip() for line in lines if not line.strip().startswith(("/usr/lib/", "/System/"))]


def relocate(stage):
    """Makes the engine and every library it needs look in lib/ next to the engine, and drops the other libraries."""
    needed, todo = {}, [stage / "katago"]
    while todo:
        path = todo.pop()
        path.chmod(0o755)
        changes = ["-id", f"@rpath/{path.name}"] if path.suffix == ".dylib" else ["-add_rpath", "@executable_path/lib"]
        for old in libraries(path):
            name = Path(old).name
            if name == path.name:
                continue
            real = stage / "lib" / name
            if not real.exists():
                sys.exit(f"{path.name} needs {old}, which none of the bottles has")
            changes += ["-change", old, f"@rpath/{name}"]
            if name not in needed:
                needed[name] = real
                if real.is_symlink():
                    content = real.resolve().read_bytes()
                    real.unlink()
                    real.write_bytes(content)
                todo.append(real)
        run("install_name_tool", *changes, path)
    for path in (stage / "lib").iterdir():
        if path.name not in needed:
            path.unlink()
    for path in [*(stage / "lib").iterdir(), stage / "katago"]:
        run("codesign", "--force", "--sign", "-", path)


def contents(folder):
    """Every file with its checksum, except the stamp that lists them."""
    return {str(p.relative_to(folder)): sha256(p) for p in sorted(folder.rglob("*")) if p.is_file() and p.name != "stamp.json"}


def complete():
    """Whether the folder was made by this script as it is now, and every file is as it was then."""
    stamp = TARGET / "stamp.json"
    if not stamp.exists():
        return False
    made = json.loads(stamp.read_text())
    return os.access(TARGET / "katago", os.X_OK) and made.get("recipe") == json.loads(json.dumps(STAMP)) and made.get("files") == contents(TARGET)


def main():
    if complete():
        print(f"ok: {TARGET.relative_to(ROOT)}")
        return 0
    if "--check" in sys.argv[1:]:
        print("build/katago/ is missing or old. Run: python3 scripts/release/fetch_katago.py")
        return 1
    stage = ROOT / "build/katago.new"
    shutil.rmtree(stage, ignore_errors=True)
    for name, _, sha in BOTTLES:
        unpack(name, download(name, sha), stage)
    if sha256(stage / NETWORK) != NETWORK_SHA:
        sys.exit("the network has another checksum than the one in this script")
    (stage / NETWORK).rename(stage / "network.bin.gz")
    shutil.copy(download_people(), stage / "human.bin.gz")
    shutil.copy(ROOT / "scripts/release/licenses/network-LICENSE.txt", stage / "licenses")
    relocate(stage)
    (stage / "stamp.json").write_text(json.dumps({"recipe": STAMP, "files": contents(stage)}, indent=1))
    shutil.rmtree(TARGET, ignore_errors=True)
    stage.rename(TARGET)
    print(f"ok: {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
