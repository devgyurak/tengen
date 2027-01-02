# Tengen

A desktop app for learning Go. Play a move, see what happens, ask why, and try again from the same position.

- **Your own problems**: import SGF files, also whole collections. They are graded by the variations in the file.
- **A curriculum of short lessons**: from liberties, ladders, ko and seki to shape, the opening, joseki, the endgame and a few classic problems. The app recommends where to begin.
- **Life-and-death problems in four levels**, from two eyes to long reading. When a move fails, the board plays the refutation. 30 problems so far.
- **19×19 games against KataGo** on your own computer, by Chinese or Korean rules. It plays at five strengths: like people of about 20 kyu, 14 kyu, 5 kyu or 3 dan, or as well as it can. No account, no network.
- **"Why?"** compares your move with KataGo's: the expected moves, the lead, the chance to win, and how natural the move looks without reading. Play any of it out on the board and come back.
- **Explanations in words**, if you connect an LLM. Every service with an OpenAI-compatible API works: OpenAI, Anthropic, Gemini, OpenRouter, or Ollama and LM Studio on your own computer. They only put into words what was calculated. Sentences that do not agree with the calculation are left out.
- English, Chinese, Korean and Japanese.

The app is not released yet. No person has reviewed the problems and lessons, so they carry a mark.

## Build it

You need macOS 15 or later on Apple silicon, Python 3.11 or later, and the command line tools of Xcode.

```bash
scripts/setup_blood.sh                      # the Blood compiler, about 250 MB
python3 scripts/release/fetch_katago.py     # KataGo and its networks, about 220 MB
python3 scripts/release/bundle.py           # build/Tengen.app
open build/Tengen.app
```

KataGo takes up to a minute to start the first time. Problems work at once.

## What leaves your computer

Nothing, until you set up an LLM service and agree. Then each question sends its text, the position and the analysis to that service. Names and comments of your games stay here. Each service has its own key, kept in the keychain of macOS and sent to that service only.

Games and results are in `~/Library/Application Support/Tengen`.

## Read more

- [What the app does and why](docs/spec.md)
- [How it is built](docs/architecture.md)
- [The problems: where they come from and how to review them](docs/problems.md)
- [Building it for other people](docs/release.md)
- [Working on it with coding agents](AGENTS.md)
