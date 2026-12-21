# Nova agent guide

Nova: push-to-talk dictation and meeting transcription for Windows. Python app in `src/wisper`, Rust UI (`nova-ui`, Rune) in `ui/`.

## Where to start

- Python: `src/wisper/README.md`. Rust: `ui/src/README.md`.
- Every folder has a `README.md` listing its entries. Read the READMEs down to the folder you need, then open the one file. Do not grep the tree first.
- Python and Rust talk with JSON lines over stdin/stdout: `src/wisper/ui/rune/` and `ui/src/protocol/`.
- Architecture map: `docs/architecture.svg`. Feature guides: `docs/cohere.md`, `docs/meetings.md`.

## Layout rules

Guarded by `tests/test_layout.py`, `tests/test_rust_layout.py` and `tests/test_readmes.py`. Exceptions are listed in those two layout tests.

- One definition per file, the file named after it: `def _tick_partial` in `_tick_partial.py`, `OverlayHUD` in `overlay_hud.py`.
- A class file only attaches its methods: `on_press = on_press`. Constructor lives in `init.py`, attached as `__init__ = __init__`. Properties: `name = property(name)`. Static methods: `staticmethod(...)`. Dataclasses keep their fields and validation (see EXCEPTIONS in `tests/test_layout.py`).
- Folder constants in `constants.py` (`constants.rs`). Mutable module state in `state.py`.
- Every `__init__.py` is empty (except `src/wisper/__init__.py`). No re-export shims: import the defining file, e.g. `from wisper.dictation.orchestrator.orchestrator import Orchestrator`.
- Rust: `mod.rs` holds no definitions: only `mod`/`use`/`pub use` lines, `//!` docs and attributes such as `#[cfg(test)] mod tests;`.
- A module docstring stays in its file; when a former module was split into a folder, its docstring opens the folder README. Never delete docstrings or explanatory comments.
- In method files: never `super()` without arguments, never `self.__x` (name mangling breaks outside the class body).
- A method file never imports its class file.
- Keep lazy imports lazy (torch, sherpa_onnx, pyaudiowpatch, av). `tests/test_startup_imports.py` pins this.
- Do not add top-level folders under `src/wisper` that shadow stdlib or installed names (`tests/test_module_names.py`).

## Adding a function or method

1. Create the file named after it, with only that definition.
2. Method: attach it in the class file. Function: import it from its file where used.
3. Add a README line in that folder: `` - `name.py` — what it does. `` `tests/test_readmes.py` fails otherwise.

## Tests

- A test patching a name must patch it where it is read: for a top-level `from X import name`, patch it in every module that imports it; for an import inside a function, patch it in the defining module X.
- Python (repo root): `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`, or `uv run --extra meetings --extra dev python -m pytest -q -p no:cacheprovider`. Bare `uv run pytest` fails on Windows.
- Rust: `cargo test` in `ui/`.

## Build

- Rune variant: `uv run --extra cohere --extra meetings --extra dev python scripts/build.py --link-models` gives `dist/Nova/Nova.exe` and `nova-ui.exe`.
- tkinter variant: add `--tk`, output `dist/NovaTk/`.
- Smoke: `dist/Nova/Nova.exe --check-audio <wav>` exits 0 and `dist/Nova/nova.log` has `Audio check (cohere)`.
- Dev run: `uv run --extra cohere --extra meetings python src/wisper/app.py`.
