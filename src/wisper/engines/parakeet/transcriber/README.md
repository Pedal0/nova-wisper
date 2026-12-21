# engines/parakeet/transcriber — Transcriber, the sherpa-onnx Parakeet-TDT wrapper

`Transcriber`, the sherpa-onnx + Parakeet-TDT wrapper; each method has its own file.

- `_build.py` — builds the sherpa-onnx offline recognizer.
- `_result.py` — decodes samples and returns the raw sherpa result.
- `init.py` — constructor: stores the settings and loads the model.
- `load.py` — builds the recognizer, falling back to CPU when CUDA fails.
- `loaded.py` — property: true while the recognizer is in memory.
- `transcribe.py` — returns the text of an audio buffer.
- `transcribe_timed.py` — returns (token, start, duration) per token.
- `transcriber.py` — the `Transcriber` class, assembled from the method files.
- `unload.py` — frees the recognizer.
