# dictation/orchestrator/text — decoding and buffering of chunk text

Decoding and buffering of chunk text.

- `_commit.py` — buffers the text of the first samples and drops that audio.
- `_commit_chunk.py` — transcribes a chunk, buffers it and updates the overlay.
- `_continued.py` — lowercases the first letter when a cut fell inside a sentence.
- `_decode.py` — transcribes samples, skipping unchanged audio.
- `_preview.py` — shows buffered chunks plus the live tail on the overlay.
