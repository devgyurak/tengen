# Building the app for users

What goes into the app besides our own code. Releases themselves wait for the user.

## KataGo and its network

`python3 scripts/release/fetch_katago.py` puts KataGo, its network and the libraries it needs into `build/katago/`. It downloads about 120 MB once, compares every file with the checksums in the script, and installs nothing on the computer. `--check` compares every file in the folder with the list made when it was put together, and that `katago` can be started. The folder can be moved: the engine finds its libraries next to itself.

| Part | Version | Comes from |
| --- | --- | --- |
| KataGo | 1.19.0 | Homebrew bottle for macOS 15 on Apple silicon |
| Network | `kata1-b18c384nbt-s9996604416-d4316597426` | In the KataGo bottle |
| `libzip`, `abseil`, `protobuf`, `xz`, `zstd` | Pinned in the script | Homebrew bottles |

`build/katago/licenses/` holds the license of every part, they must be in the app. That of the network is not in a bottle; it comes from `scripts/release/licenses/`.

To change a version, change name and checksum in the script, run it, and run the tests with the tag `live_katago`.
