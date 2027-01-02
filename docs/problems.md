# Problems and lessons

The life-and-death problems and the lessons of the app: what a file holds, where they come from, and who confirms them. How a problem is judged while someone solves it is in the [spec](spec.md#4-how-problems-are-judged).

## A file

One problem is one SGF in `content/problems/`. Any Go editor opens it. Properties that start with `TG` hold what SGF has no word for; the list is at the top of `packages/core/src/problem.blood`, which also refuses a file that lacks one.

- Black moves first in all of them.
- The tree holds every move whose result is certain. A move that fails has the refutation after it, a move that works has one answer, the one that takes longest. Moves that play around the target does not reach are free research and get no verdict.
- `TGVE` goes up when position, moves or level change, because earlier results refer to it. The gate compares with the last commit, and CI also with the commit before the push or pull request (`TENGEN_BASE`).

## Where they come from

`scripts/problems find SEED TRIES LENGTH` makes positions by chance and solves them completely. It prints those with one solution, without any move that depends on ko or seki. The same seed gives the same ones. A person, or an agent, picks natural shapes, turns them to another corner and writes the idea in four languages.

Nothing is copied from books, sites or other apps.

`scripts/problems trees FILE` writes the tree of a position that somebody drew: a file with everything but the moves. It leaves a problem with moves alone. `show` draws files as text. The skill `problems` describes the whole way from an idea to a file.

## Problems of the user

The app imports SGF files of the user (`packages/core/src/draft.blood`) and keeps them in its database, never in `content/`. Such a problem has `TGRV[own]` and `TGAC[file]`: its verdicts come from the file, not from the solver, and it has no idea for a hint. It needs no mistake, because many files have the solution only. Which marks count is at the top of `draft.blood`: a comment has to begin with the word, and a line that is not certain gets no grade. A file whose comments are in another encoding than UTF-8 is refused unless it uses `RIGHT`. `TGID` is calculated from position, moves and target, so importing a file twice gives one problem.

## Lessons

One lesson is one SGF in `content/lessons/`. The root holds its name, level and review. Each page is a branch of the root with a position and its words. The properties are listed at the top of `packages/core/src/lesson.blood`.

- A page shows moves (the moves follow the position), or sets an exercise (`TGAI` names the task, `TGTA` the stones), or does neither.
- `TGCL` says what the words claim about the stones in `TGTA`: alive, dead, seki or joined. `TGNO` names points where no move is possible. Both are checked, so that no page teaches something false. Seki means that both sides share liberties, neither can take the other, and whoever fills a shared one is taken. Give a claim also to a page that only counts on stones being alive.
- The moves of an exercise are not written by hand: `scripts/problems trees content/lessons/*.sgf` works them out. The number in `TGMV` says within how many moves the task has to be done. Where a slower move would do it too, the words of the page say how many: otherwise the app calls a move wrong that only takes longer. An exercise that is too large to read to the end gets no tree: nothing is called a mistake because the reader stopped.
- The names of the files give the order within a level. `TGVE` goes up when a position, a move or the level changes. Other words need no new version.

`scripts/problems lessons content/lessons/*.sgf` checks all of them again, and so does the gate. For tasks about life it uses the solver of a closed area. Captures, connections and ladders happen on the open board; there `reading` searches for forced captures up to a depth of 13 moves, and beyond that it follows only attacks that leave one liberty. It can miss a slower capture, so an exercise must not depend on one.

## The solver

`packages/solver/` looks at a closed area: everything that play around the target can reach, up to 24 points. Attackers around it count as safe, so they need at least five liberties outside.

| File in `packages/solver/src/` | What it does |
| --- | --- |
| `area` | The area, and captures in it. It does not use the rules in `core`, so that the two check each other |
| `solved` | Every state that play can reach, and who wins it. A side wins only if it also wins when the other one may take back each ko at once. What nobody wins is ko or seki |
| `tree` | The tree of a problem from its solution, also of one that somebody drew |
| `check` | Compares a file with the solution: each verdict, missing moves, weak answers, the length of the main line and the level |
| `find` | Positions by chance |
| `reading` | Forced captures and connections on the open board |
| `lessons` | Compares each page of a lesson with what was calculated, and writes the trees of its exercises |

`scripts/problems check content/problems/*.sgf` solves all files again. The gate does it after every change of problems, core or solver. An answer that wins more slowly than another is an error too when the solver finds one that ends the fight at once (`SlowRefutation`). `scripts/problems reviewed` names the files that no person has reviewed.

## Review by a person

The solver proves who wins. It does not know whether a problem teaches anything, whether the level is right, or whether the idea is well put. So every problem and every lesson starts with `TGRV[machine]`; the app then shows a mark and leaves the result out of the statistics, and `scripts/release/bundle.py --final` refuses it.

A reviewer plays the problem in the app and looks at:

1. Is the position natural, and is the first move the point of it?
2. Does the level fit its description in the [spec](spec.md#levels-of-difficulty)? If not, change `TGLV` and raise `TGVE`.
3. Is the idea true, helpful, and not yet the solution, in every language the reviewer reads?

Then the file gets `TGRV[human:<name>:<YYYY-MM-DD>]`. The name is public, because it is part of the app.
