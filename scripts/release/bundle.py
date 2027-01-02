#!/usr/bin/env python3
"""Builds the app: build/Tengen.app, with KataGo, its network, the problems, the lessons and all licenses inside.

    python3 scripts/release/bundle.py            # preview: may hold problems and lessons that no person has reviewed; the app marks them
    python3 scripts/release/bundle.py --final    # for users: refuses them

The app is signed for this computer only. Other people need a signature with an Apple developer account and a
notarization, which is for the owner of the account (docs/release.md).
"""

import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

import fetch_katago
import icon

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "build/Tengen.app"
VERSION = "0.1.0"
KINDS = ("problems", "lessons")
INFO = {
    "CFBundleIdentifier": "app.tengen",
    "CFBundleName": "Tengen",
    "CFBundleDisplayName": "Tengen",
    "CFBundleExecutable": "tengen",
    "CFBundleIconFile": "tengen.icns",
    "CFBundlePackageType": "APPL",
    "CFBundleShortVersionString": VERSION,
    "CFBundleVersion": VERSION,
    "CFBundleInfoDictionaryVersion": "6.0",
    # The dialogs of the system follow these.
    "CFBundleDevelopmentRegion": "en",
    "CFBundleLocalizations": ["en", "zh-Hans", "ko", "ja"],
    "LSApplicationCategoryType": "public.app-category.education",
    "LSArchitecturePriority": ["arm64"],
    "LSMinimumSystemVersion": "15.0",
    "NSHighResolutionCapable": True,
}


def unreviewed(folder):
    """The problems or lessons that no person has reviewed."""
    done = subprocess.run([str(ROOT / "scripts/problems"), "reviewed", *map(str, sorted(folder.glob("*.sgf")))], capture_output=True, text=True, cwd=ROOT)
    if done.returncode not in (0, 1):
        sys.exit(f"scripts/problems reviewed: {done.stdout}{done.stderr}")
    names = [Path(line).name for line in done.stdout.splitlines() if line.endswith(".sgf")]
    if done.returncode and not names:
        sys.exit(f"scripts/problems reviewed: {done.stdout}{done.stderr}")
    return names


def outside(program):
    """Libraries that another computer does not have."""
    lines = subprocess.run(["otool", "-L", str(program)], check=True, capture_output=True, text=True).stdout.splitlines()[1:]
    return [line.split(" (")[0].strip() for line in lines if not line.strip().startswith(("/usr/lib/", "/System/", "@rpath/"))]


def main():
    for kind in KINDS:
        if not any((ROOT / "content" / kind).glob("*.sgf")):
            sys.exit(f"there are no {kind} in content/{kind}/")
        if "--final" in sys.argv[1:] and (names := unreviewed(ROOT / "content" / kind)):
            sys.exit(f"{len(names)} {kind} were reviewed by no person: {', '.join(names)}")
    if not fetch_katago.complete():
        sys.exit("build/katago/ is missing or old. Run: python3 scripts/release/fetch_katago.py")
    stage = ROOT / "build/Tengen.new"
    shutil.rmtree(stage, ignore_errors=True)
    resources = stage / "Contents/Resources"
    (stage / "Contents/MacOS").mkdir(parents=True)
    program = stage / "Contents/MacOS/tengen"
    subprocess.run([str(ROOT / "scripts/blood"), "build", "tengen.main", "--release", "-o", str(program)], check=True, cwd=ROOT)
    if foreign := outside(program):
        sys.exit(f"the program needs libraries that users do not have: {', '.join(foreign)}")
    shutil.copytree(fetch_katago.TARGET, resources / "katago")
    for kind in KINDS:
        (resources / kind).mkdir()
        for path in (ROOT / "content" / kind).glob("*.sgf"):
            shutil.copy(path, resources / kind)
    icon.write(resources / "tengen.icns")
    (stage / "Contents/Info.plist").write_bytes(plistlib.dumps(INFO))
    for path in [*(resources / "katago/lib").glob("*.dylib"), resources / "katago/katago", stage]:
        subprocess.run(["codesign", "--force", "--sign", "-", str(path)], check=True, capture_output=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(stage)], check=True)
    shutil.rmtree(APP, ignore_errors=True)
    stage.rename(APP)
    print(f"ok: {APP.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
