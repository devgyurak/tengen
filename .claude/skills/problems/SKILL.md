---
# Generated from .agents/skills/problems/SKILL.md by scripts/agentic/gen_agents.py. Do not edit.
name: problems
description: Researches and designs life-and-death problems and lessons for Tengen, from the idea to a checked file that waits for a human reviewer. Use when the user wants new problems or lessons, asks what a level should teach, or wants a position turned into a problem.
---

# Problems and lessons

A problem is yours to draw and the solver's to prove. Its level and its release belong to a person. What a file holds is in `docs/problems.md`.

## 1. Find out what is missing

1. Count what there is: `scripts/problems show content/problems/*.sgf` draws every problem with its level. Compare with the techniques and depths in `docs/spec.md#levels-of-difficulty`, and with the lessons of the level.
2. Name the gap in one sentence, such as "elementary has no throw-in". One problem has one idea.

## 2. Research

Look for what a technique is, in which order books teach it, and which shapes show it. Take ideas, never positions.

- **Do not copy** a problem from a book, site, app or collection, also not turned, mirrored or with a stone moved. Problem sites do not pass on the rights of their authors.
- **Old classics** (Xuanxuan Qijing, Guanzi Pu, Gokyo Shumyo, Igo Hatsuyoron): the positions are free, but a modern edition's corrections, selection and comments can be protected. Use one only from a source you can name, with the scan or edition in `TGSO` and the reason in `TGPE`, and ask the user first. `docs/problems.md#classics` says which one is in use and how its stones and moves were checked.
- Write down the pages you used, and give them to the user as links.

## 3. Design

Two ways lead to a position:

- **By chance**: `scripts/problems find SEED TRIES LENGTH [LEAST MOST]`. `LENGTH` is the number of moves of the main line, `LEAST` and `MOST` the points of the eye space. Most results look odd. Keep the few that could come from a game.
- **By hand**: draw the stones for an idea. Leave out `TGRE` and all moves; the solver writes them.

A good problem:

- looks like the end of a real fight, without stones that serve nothing. Take away each stone once: if the solution stays the same, leave it out;
- has one first move that solves it, and it is the idea, not the only move that is left;
- has a tempting wrong move, the one a player of that level would try first, with a refutation that teaches something;
- does not depend on ko, seki or stones far away. Attackers need at least five liberties outside;
- is not a problem that is already there, turned or mirrored.

Black moves first. Spread problems over corners and sides, and keep problems to live and to kill in balance.

## 4. Make the file

1. Copy the head of a file in `content/problems/`, with a new `TGID`, `TGVE[1]` and `TGRV[machine]`. Propose a level in `TGLV`.
2. `scripts/problems trees FILE` solves it and writes every certain move. It refuses what is no problem, has several solutions, or has no closed area. It prints the length of the main line. Never write or correct moves by hand.
3. Write the idea (`TGHE`) in four languages. It says where to look, not where to play. `TGKE` marks stones that matter, and not the solving move alone.
4. `scripts/problems check FILE`, then `scripts/problems show FILE`, and look at the drawing once more as the person who has to solve it.

For a lesson, follow `docs/problems.md#lessons` and choose its subject (`TGSU`). Ask KataGo about every move that is shown and cannot be proved. Give each page a claim (`TGCL`, `TGNO`) where its words say something about stones, and read the words in all four languages against the board: nothing else compares them.

## 5. Hand over

Report the new files with a drawing, the idea, the proposed level with its reason, and the sources. Name the languages that no reader has checked. `TGRV` stays `machine` until the user names a person who reviewed it (`docs/problems.md#review-by-a-person`); never enter a name yourself.

If the user only wants a problem for themselves, the app can import it as an SGF. It needs no review then, and it is not part of the repository.
