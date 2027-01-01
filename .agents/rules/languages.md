---
paths:
  - "packages/gui/**"
  - "packages/coach/**"
  - "content/**"
---

# Languages

The app speaks English, Chinese, Korean and Japanese. All four are complete, or the text is not done.

- Every text is a case of one closed type in `packages/gui/src/text/`, one file per language, each matching all cases without a catch-all. A missing text then fails to compile.
- A text with a number, a player or a point is one case with parameters. Do not join sentences from pieces: word order, particles and plurals differ.
- Go terms come from the glossary of each language. Do not translate them word by word, and use the same word in screens, problems and explanations.
- You may draft translations. Say in the report which ones no reader of the language has checked.
- The LLM answers in the language of the app, whatever language the question has. Its instructions contain the glossary of that language.
- Changing the language keeps the board, the branch and the conversation.
- Leave room: the same text can be twice as long in English. Check that all glyphs exist and that Chinese and Japanese use their own forms of shared characters.
- Coordinates, SGF and log messages are not translated.
