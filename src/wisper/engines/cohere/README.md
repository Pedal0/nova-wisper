# engines/cohere — the Cohere Transcribe engine

The Cohere Transcribe engine, run with Transformers on local weights.

- `_torchaudio_ready.py` — tells whether torchaudio can align words.
- `_words.py` — turns aligned chunks into timed words.
- `cohere_transcriber/` — the `CohereTranscriber` class, one method per file.
