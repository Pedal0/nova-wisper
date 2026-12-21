# engines/cohere/cohere_transcriber — CohereTranscriber, one file per method

`CohereTranscriber`, Cohere Transcribe 2 / Nano on local weights; each method has its own file.

- `_run.py` — shared decoding path for text and word times.
- `cohere_transcriber.py` — the `CohereTranscriber` class, assembled from the method files.
- `init.py` — constructor: stores the settings and loads the model.
- `load.py` — loads the processor and model onto the device.
- `loaded.py` — property: true while the model is in memory.
- `transcribe.py` — returns the text of an audio buffer.
- `transcribe_timed.py` — returns (word, start, duration) per word, or None.
- `unload.py` — frees the model and the GPU cache.
