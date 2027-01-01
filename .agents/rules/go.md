---
paths:
  - "packages/core/**"
  - "packages/app/**"
---

# Go rules and use cases

- The core is the only judge of legality: turn, occupied points, suicide, ko and repetition. It plays every move, whoever proposes it.
- Coordinates: one type for a point. Convert at the edges: SGF and KataGo name the same point differently, and KataGo's letters skip I.
- A position ID covers everything that changes the meaning of an answer: stones, turn, ko state, rules, komi, and where in which tree the position is. Equal stones after a take-back are not the same request.
- Compare the ID when an answer arrives, not when it was asked. Drop answers for another position.
- The main line and the research branch have different types or owners, so that code for explanations cannot append to the main line.
- Korean and Chinese rules are one closed type. Match both cases wherever counting, captures, ko, komi or the engine is concerned; no default that stands for "the other one".
- Count the same final positions by both rules in the tests: with prisoners, dead stones, seki, and an unequal number of moves.
- Two passes end a game only after the user agreed on the dead stones. The final result and an estimate of the engine are different types.
- Grading has more than two outcomes: solved, failed, undecided, free research. Only a reviewed node gives solved or failed.
- Life that depends on ko, seki or an outside connection is a result of its own, never plain "alive" or "dead".
- SGF: keep what you do not understand, and write back what you read. Variations, escapes and setup stones included.
- Difficulty is a closed enum and a required field. A problem without one does not load.
