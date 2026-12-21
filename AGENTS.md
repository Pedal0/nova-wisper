# Nova agent guide

Nova: push-to-talk dictation and meeting transcription for Windows. Python app in `src/wisper`, Rust UI (`nova-ui`, Rune) in `ui/`; they talk in JSON lines over stdin/stdout.

Find your task below, read the folder `README.md` it names (its heading names the folder's job, its lines list every entry), then open the one file. Do not grep the tree first. Before a change that other files depend on, read `docs/change-impact.md`. Architecture map: `docs/architecture.svg`. Feature guides: `docs/cohere.md`, `docs/meetings.md`.

Deliberate ICM deviations: each folder's `README.md` plays the role of ICM's `CONTEXT.md` (code folders are shelves, not pipeline stages, so no inputs, outputs or check section); READMEs are hand-written, and `tests/test_readmes.py` keeps them complete instead of a generated index; the layout rules below stay in this entry file (about 1,500 tokens, above ICM's 800) because every edit needs them.

## Where things live

| Area | Python | Rust UI |
|---|---|---|
| Startup and wiring | `src/wisper/startup/` (entry: `src/wisper/app.py`) | `ui/src/main.rs` |
| Dictation: hotkey, capture, orchestrator, injection | `src/wisper/dictation/` | `ui/src/pill/` |
| Speech engines and model files | `src/wisper/engines/` | |
| Meetings: capture, worker, minutes, store, window | `src/wisper/meetings/` | `ui/src/meetings/` |
| Voice notes | `src/wisper/notes/` | `ui/src/notes/` |
| Voice app launcher | `src/wisper/launcher/` | `ui/src/apps/`, `ui/src/win_icons/` |
| Settings: `Config`, Paramètres window | `src/wisper/config/`, `src/wisper/settings/` | `ui/src/settings/` |
| Rune bridge, tray, tkinter interface | `src/wisper/ui/` | `ui/src/protocol/`, `ui/src/dispatcher/`, `ui/src/tray/` |
| Shared helpers and look | `src/wisper/shared/` | `ui/src/theme/`, `ui/src/widgets/`, `ui/src/lens/` |
| Outside the app | `tests/` (pytest; Rust tests are `tests.rs` files), `scripts/` (build, model downloads, benchmark), `hooks/` (PyInstaller hook), `docs/` (guides, change impact) | |

## Route by task

| If you need to … | Go to |
|---|---|
| change dictation chunking or sentence cuts | `src/wisper/dictation/orchestrator/chunking/README.md` |
| change the wake word or voice commands | `src/wisper/dictation/orchestrator/README.md` (`constants.py`, `routing/`) |
| change a transcription engine or its model files | `src/wisper/engines/README.md` |
| change the dictation pill | `src/wisper/ui/rune/README.md` (`rune_pill.py`), `ui/src/pill/README.md`; tkinter: `src/wisper/ui/tk/overlay/README.md` |
| change the tray menu | `src/wisper/ui/rune/rune_tray/README.md`, `ui/src/tray/README.md` |
| change Notes | `src/wisper/notes/note_manager/README.md`, `ui/src/notes/README.md` |
| change the app launcher's LLM call | `src/wisper/launcher/README.md` (`_call_llm.py`) |
| add a setting or change the Paramètres window | `src/wisper/config/README.md`, `src/wisper/settings/README.md`, `ui/src/settings/README.md` |
| change meeting recording | `src/wisper/meetings/capture/README.md` |
| change meeting transcription | `src/wisper/meetings/worker/README.md` |
| change the minutes or translation prompt | `src/wisper/meetings/summary/request/README.md` (`_request.py`), `src/wisper/meetings/summary/translation/README.md` (`translate_minutes.py`) |
| change the Réunions window | `src/wisper/meetings/manager/meeting_manager/README.md`, `ui/src/meetings/README.md` |
| change a Python ↔ Rust message | `src/wisper/ui/rune/README.md`, `ui/src/protocol/README.md` |
| change startup wiring | `src/wisper/startup/nova_app/build/README.md` |
| set up, run, build or package | `README.md` (Setup, Build); `--link-models` in `scripts/build.py`; smoke test `--check-audio` in `docs/cohere.md` |
| know what else a change hits | `docs/change-impact.md` |

## Layout rules

Guarded by `tests/test_layout.py`, `tests/test_rust_layout.py` and `tests/test_readmes.py`. Exceptions are listed in those two layout tests.

- One definition per file, the file named after it: `def _tick_partial` in `_tick_partial.py`, `OverlayHUD` in `overlay_hud.py`. Folder constants in `constants.py` (`constants.rs`). Mutable module state in `state.py`.
- A class file only attaches its methods: `on_press = on_press`. Constructor lives in `init.py`, attached as `__init__ = __init__`. Properties: `name = property(name)`. Static methods: `staticmethod(...)`. Dataclasses keep their fields and validation (see EXCEPTIONS in `tests/test_layout.py`).
- Every `__init__.py` is empty (except `src/wisper/__init__.py`). No re-export shims: import the defining file, e.g. `from wisper.dictation.orchestrator.orchestrator import Orchestrator`. Rust: `mod.rs` holds no definitions: only `mod`/`use`/`pub use` lines, `//!` docs and attributes such as `#[cfg(test)] mod tests;`.
- A module docstring stays in its file; when a former module was split into a folder, its docstring opens the folder README. Never delete docstrings or explanatory comments.
- In method files: never `super()` without arguments, never `self.__x` (name mangling breaks outside the class body). A method file never imports its class file.
- Keep lazy imports lazy (torch, sherpa_onnx, pyaudiowpatch, av): `tests/test_startup_imports.py` pins this. Do not add top-level folders under `src/wisper` that shadow stdlib or installed names (`tests/test_module_names.py`).
- Adding a function or method: create the file named after it, with only that definition; attach a method in its class file, import a function from its file where used; add a README line in that folder, `` - `name.py` — what it does. `` (`tests/test_readmes.py` fails otherwise).

## Tests

- A test patching a name must patch it where it is read: for a top-level `from X import name`, patch it in every module that imports it; for an import inside a function, patch it in the defining module X.
- Python (repo root): `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`, or `uv run --extra meetings --extra dev python -m pytest -q -p no:cacheprovider`. Bare `uv run pytest` fails on Windows. Rust: `cargo test` in `ui/`.
