# meetings/worker/text

Text helpers for ASR windows that overlap or continue.

- `trim_context.py` — drops words repeated from the previous text.
- `last_sentence.py` — finds the start and text of the last sentence of timed words.
- `opens_with.py` — tells whether a new decode starts with the sentence it takes over.
- `continues.py` — tells whether a segment continues the prior one across a file boundary.
