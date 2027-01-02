# Problems

The life-and-death problems of the app: what a file holds, where they come from, and who confirms them. How a problem is judged while someone solves it is in the [spec](spec.md#4-how-problems-are-judged).

## A file

One problem is one SGF in `content/problems/`. Any Go editor opens it. Properties that start with `TG` hold what SGF has no word for; the list is at the top of `packages/core/src/problem.blood`, which also refuses a file that lacks one.

- Black moves first in all of them.
- The tree holds every move whose result is certain. A move that fails has the refutation after it, a move that works has one answer, the one that takes longest. Moves that play around the target does not reach are free research and get no verdict.
- `TGVE` goes up when position, moves or level change, because earlier results refer to it. The gate compares with the last commit, and CI also with the commit before the push or pull request (`TENGEN_BASE`).

## Where they come from

`scripts/problems find SEED TRIES LENGTH` makes positions by chance and solves them completely. It prints those with one solution, without any move that depends on ko or seki. The same seed gives the same ones. A person, or an agent, picks natural shapes, turns them to another corner and writes the idea in four languages.

Nothing is copied from books, sites or other apps.

## The solver

`packages/solver/` looks at a closed area: everything that play around the target can reach, up to 24 points. Attackers around it count as safe, so they need at least five liberties outside.

| File in `packages/solver/src/` | What it does |
| --- | --- |
| `area` | The area, and captures in it. It does not use the rules in `core`, so that the two check each other |
| `solved` | Every state that play can reach, and who wins it. A side wins only if it also wins when the other one may take back each ko at once. What nobody wins is ko or seki |
| `tree` | The tree of a problem from its solution |
| `check` | Compares a file with the solution: each verdict, missing moves, weak answers, the length of the main line and the level |
| `find` | Positions by chance |

`scripts/problems check content/problems/*.sgf` solves all files again. The gate does it after every change of problems, core or solver. An answer that wins more slowly than another is an error too when the solver finds one that ends the fight at once (`SlowRefutation`). `scripts/problems reviewed` names the files that no person has reviewed.

## Review by a person

The solver proves who wins. It does not know whether a problem teaches anything, whether the level is right, or whether the idea is well put. So every problem starts with `TGRV[machine]`; the app then shows a mark and leaves the result out of the statistics, and `scripts/release/bundle.py --final` refuses it.

A reviewer plays the problem in the app and looks at:

1. Is the position natural, and is the first move the point of it?
2. Does the level fit its description in the [spec](spec.md#levels-of-difficulty)? If not, change `TGLV` and raise `TGVE`.
3. Is the idea true, helpful, and not yet the solution, in every language the reviewer reads?

Then the file gets `TGRV[human:<name>:<YYYY-MM-DD>]`. The name is public, because it is part of the app.
