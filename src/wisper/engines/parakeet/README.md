# engines/parakeet — the Parakeet-TDT engine on sherpa-onnx

The Parakeet-TDT engine, run with sherpa-onnx.

- `load_sherpa.py` — preloads ONNX Runtime's DLL and imports sherpa_onnx.
- `sherpa_has_cuda.py` — tells whether the installed sherpa-onnx ships the CUDA provider.
- `transcriber/` — the `Transcriber` class, one method per file.
