# Building the app for users

What goes into the app besides our own code. Releases themselves wait for the user.

## KataGo and its network

`python3 scripts/release/fetch_katago.py` puts KataGo, its two networks and the libraries it needs into `build/katago/`. It downloads about 220 MB once, compares every file with the checksums in the script, and installs nothing on the computer. `--check` compares every file in the folder with the list made when it was put together, and that `katago` can be started. The folder can be moved: the engine finds its libraries next to itself.

| Part | Version | Comes from |
| --- | --- | --- |
| KataGo | 1.19.0 | Homebrew bottle for macOS 15 on Apple silicon |
| Network | `kata1-b18c384nbt-s9996604416-d4316597426` | In the KataGo bottle |
| Network that imitates people by rank | `b18c384nbt-humanv0` | [Release 1.15.0 of KataGo](https://github.com/lightvector/KataGo/releases/tag/v1.15.0) |
| `libzip`, `abseil`, `protobuf`, `xz`, `zstd` | Pinned in the script | Homebrew bottles |

`build/katago/licenses/` holds the license of every part, they must be in the app. That of the networks is not in a bottle; it comes from `scripts/release/licenses/`. The [page of the license](https://katagotraining.org/network_license/) names both.

To change a version, change name and checksum in the script, run it, and run the tests with the tag `live_katago`.

## The app

`python3 scripts/release/bundle.py` builds `build/Tengen.app`: the program, KataGo with its networks, the problems, the lessons, the icon and all licenses. It runs on macOS 15 or later on Apple silicon, without developer tools and without a network. The script stops when the program needs a library that other computers do not have. A KataGo that is on the computer already is not needed, but the user can choose it in the settings.

| Build | Problems |
| --- | --- |
| Without an option: a preview | All. Those that no person has reviewed have a mark in the app, and their results count in no statistics |
| `--final`: for users | Refuses to build while one problem or lesson has no review by a person ([problems](problems.md#review-by-a-person)) |

The app is signed for this computer only (`codesign --sign -`). To give it to others, the owner of an Apple developer account signs it with a Developer ID and has it notarized; otherwise macOS refuses to open a download.

A trial run that leaves your own data and keychain alone:

```bash
TENGEN_DATA=/tmp/tengen-trial build/Tengen.app/Contents/MacOS/tengen
```
