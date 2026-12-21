# engines/model_process — keep the model in a child process

Keep the model in a child process so unloading actually returns RAM.

PyTorch on Windows keeps ~2 GiB after a Cohere model is released; ending the
process is the only reliable way to give that memory back.

- `_load.py` — starts the child process and waits for its ready message.
- `_receive.py` — reads one reply from the child, with timeout and suspend checks.
- `_request.py` — sends one transcription request to the child.
- `_serve.py` — child process loop: builds the engine and answers requests.
- `init.py` — constructor: stores the config and the locks.
- `load.py` — starts the engine now, after resuming.
- `loaded.py` — property: true while the child process is alive.
- `model_process.py` — the `ModelProcess` class, assembled from the method files.
- `preload.py` — warms the engine on a background thread.
- `resume.py` — allows the engine to start again after a pause.
- `transcribe.py` — transcribes audio through the child process.
- `transcribe_timed.py` — returns token timestamps through the child process.
- `unload.py` — stops the child process and frees its memory.
