# engines — speech engines, model files, child process

The speech engines: Parakeet and Cohere transcribers, their model files and the child process that hosts them.

- `assets/` — local model paths, pinned Cohere checkpoints and model validation.
- `cohere/` — the Cohere Transcribe engine.
- `create_transcriber.py` — builds the transcriber the config asks for, with the Parakeet fallback.
- `model_process/` — keeps the model in a child process so unloading returns RAM.
- `parakeet/` — the Parakeet (sherpa-onnx) engine.
