# Atomic Source Layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split `src/wisper` and `ui/src` into one definition per file, with a README in every folder, without changing behavior.

**Architecture:** Each former flat module becomes a folder named after its new home; each top-level function, class and method gets its own file named after it. A class file only attaches its methods (`on_press = on_press`). Structure tests guard the rules from the first task on, and every task ends with the full suite green.

**Tech Stack:** Python 3.11+ (uv, pytest, PyInstaller), Rust 1.99.1 with Rune (`ui/`).

**Spec:** `docs/superpowers/specs/2026-12-17-atomic-layout-design.md` (French). Read it before any task.

## Global Constraints

- Branch `refactor/atomic-layout`. One commit per task. Never merge into `main`: the user decides.
- No behavior change: no new logic, no changed strings, no changed JSON protocol or file formats. Bodies move verbatim; only import lines change.
- One top-level `def` or `class` per file. The file name equals the function name (`_tick_partial.py` holds `def _tick_partial`); a class file is the class name in snake_case (`OverlayHUD` → `overlay_hud.py`). A constructor goes in `init.py` (`def __init__`), attached with `__init__ = __init__`. A property: `name = property(name)`. A static method: `_build = staticmethod(_build)`.
- Closures stay inside their parent function. Constants of a folder go in `constants.py` (no `def` there). Module-level mutable state goes in `state.py`.
- Every `__init__.py` is empty, except `src/wisper/__init__.py` (`__version__`).
- Imports always name the defining file: `from wisper.dictation.orchestrator.orchestrator import Orchestrator`. No re-export modules, no compatibility shims.
- An import placed inside a function today stays inside that function in its new file.
- A method file never imports its class file. No `super()` without arguments, no `self.__name` attributes.
- A folder with more than ~12 entries groups its files in role subfolders, as each task names them.
- READMEs are in English: a `# <path>` title, one sentence on the folder, then one line per entry: `` - `name.py` — what it does. `` or `` - `name/` — what it holds. `` No code.
- Test command (repo root): `uv run --extra meetings --extra dev python -m pytest -q -p no:cacheprovider`. Bare `uv run pytest` fails with "Access is denied" on this PC. Baseline before Task 1: `348 passed, 7 skipped`. If the run prints nothing for 3 minutes, rerun with `-x -v` to see which test hangs.
- Commit only the files of the task: `git add -A -- src tests scripts hooks docs ui .github Nova.spec NovaDebug.spec README.md AGENTS.md CLAUDE.md` then `git commit` with the message given and the trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

### Move procedure (Python tasks 2 to 13)

Each Python move task names its source modules, destination tree, patch updates and importers, then runs these steps:

- **M1 – failing test.** Add the source file names to `MIGRATED` in `tests/test_layout.py`. Run `uv run --extra meetings --extra dev python -m pytest tests/test_layout.py -q -p no:cacheprovider`. Expected: FAIL in `test_migrated_modules_are_gone`, naming those files.
- **M2 – split.** Create the destination tree with an empty `__init__.py` per folder. One file per definition, bodies copied verbatim, each file importing only what its body uses. Module-level `logger = logging.getLogger(__name__)` is repeated in each file that logs.
- **M3 – remove and repoint.** Delete the source files. Update every importer listed in the task. Then run `git grep -nE "wisper\.(<old names>)\b|from wisper import .*\b(<old names>)\b"`. Expected: no output.
- **M4 – patches.** Apply the task's patch table: a test patches the name in every module that reads it. `monkeypatch.setattr(module, "name", …)` raises when the attribute is missing, but it cannot detect a second reader left unpatched, so follow the table.
- **M5 – READMEs.** Write `README.md` in every new folder. Update the parent READMEs: add the new folder, drop the removed files.
- **M6 – green.** Run the test command. Expected: no failure, `7 skipped`, passed count unchanged since Task 1.
- **M7 – commit.** Use the message the task gives.

## Review Focus

- **Frozen build loses Cohere.** If the PyInstaller hook no longer matches a module, Transformers is left out of the build. The build still succeeds and Cohere fails only at runtime. Expected: the built `Nova.exe --check-audio` logs `Audio check (cohere)`. Pinned by `tests/test_hooks.py` (Task 1) and by the smoke run in Task 17.
- **Patched name read by two files.** After the split, a test can patch one reader and miss another. The test then passes against real code. Expected: every reader is patched. Pinned by the patch tables in Tasks 2, 4, 8, 9, 11, 12 and 13.
- **Heavy libraries pulled in at startup.** If a lazy import moves to module level, importing the app loads torch, sherpa_onnx, pyaudiowpatch or av. Expected: `import wisper.app` loads none of them. Pinned by `tests/test_startup_imports.py` (Task 1).
- **Shadowed module names in dev runs.** `python src/wisper/app.py` puts `src/wisper` first on `sys.path`, so a new top-level folder hides any stdlib or installed package of the same name. Expected: no such name. Pinned by the `tests/test_module_names.py` extension (Task 1).
- **Child processes.** Dictation and meetings start child processes by qualified name. Expected: dev mode `python src/wisper/app.py --check-audio <wav>` and the built exe both transcribe. Pinned by `tests/test_model_process.py` and by the smoke runs in Task 17.

---

### Task 1: Structure guard tests

**Files:**
- Create: `tests/test_layout.py`, `tests/test_readmes.py`, `tests/test_hooks.py`, `tests/test_startup_imports.py`, `src/wisper/README.md`
- Modify: `tests/test_module_names.py`, `.github/workflows/tests.yml`

**Interfaces:**
- Produces:
  - `tests/test_layout.py`: `MIGRATED: list[str]` (old flat file names, relative to `src/wisper`), `PENDING: set[str]` (top-level folders not yet split: `{"overlay"}`), `EXCEPTIONS: dict[str, str]` (path relative to `src/wisper` → reason).
  - `tests/test_readmes.py`: `ROOTS: list[Path]` (`[SRC]`; Task 14 adds `ui/src`).
  - Later tasks only edit these four names.

- [ ] **Step 1: Run the baseline.** Run the test command. Expected: `348 passed, 7 skipped`.

- [ ] **Step 2: Write `tests/test_layout.py`.**
  - `SRC = Path(wisper.__file__).parent`.
  - `MIGRATED = []`, `PENDING = {"overlay"}`.
  - `EXCEPTIONS = {"__init__.py": "keeps __version__ (out of scope)", "app.py": "entry point named by Nova.spec, NovaDebug.spec, pyproject and the dev command"}`.
  - The checked files are the `*.py` files under `SRC` that sit in a folder (not directly in `SRC`) whose first path part is not in `PENDING`.

```python
def expected_name(definition: str) -> str:  # file stem for a definition name
    ...

def test_expected_name():
    assert expected_name("OverlayHUD") == "overlay_hud"
    assert expected_name("_Tree") == "_tree"
    assert expected_name("CohereTranscriber") == "cohere_transcriber"
    assert expected_name("__init__") == "init"
    assert expected_name("_tick_partial") == "_tick_partial"

def test_migrated_modules_are_gone():
    for name in MIGRATED:
        assert not (SRC / name).exists(), f"{name} should be split into a folder"

def test_one_definition_per_file():
    # each checked file not in EXCEPTIONS: at most one top-level FunctionDef/AsyncFunctionDef/ClassDef,
    # and when there is one, Path(file).stem == expected_name(definition name)

def test_init_files_are_empty():
    # every checked __init__.py, and src/wisper/__init__.py unless in EXCEPTIONS: read_text().strip() == ""

def test_methods_avoid_class_bound_features():
    # in checked files: no call to super() with zero arguments,
    # no ast.Attribute whose attr starts with "__" and does not end with "__"
```

  `expected_name` keeps the leading underscores, then inserts `_` between a lowercase letter or digit and an uppercase letter, then lowercases. `__init__` maps to `init`.

- [ ] **Step 3: Write `tests/test_readmes.py`.**
  - `ROOTS = [SRC]`.
  - The checked folders are each root, plus every subfolder except `__pycache__`, `target`, and anything under `SRC/<name>` where `name` is in `test_layout.PENDING`.
  - `test_every_folder_has_a_complete_readme`, for each checked folder:
    - `README.md` exists.
    - Every child appears in backticks: `name.py` (or `name.rs`, `name.json`…) for a file, `name/` for a folder. `README.md` and `__init__.py` are not listed.
    - Every backticked token ending in `.py`, `.rs`, `.json` or `/` names an existing child.

- [ ] **Step 4: Write `tests/test_hooks.py`.**
  - `test_every_pyinstaller_hook_names_an_importable_module`: for each `hooks/hook-*.py`, `importlib.util.find_spec(stem.removeprefix("hook-")) is not None`.
  - Also assert that at least one hook exists.

- [ ] **Step 5: Write `tests/test_startup_imports.py`.**
  - Start with `pytest.importorskip("winreg")`.
  - `test_importing_the_app_loads_no_heavy_library`:
    - Run `[sys.executable, "-c", "import sys, wisper.app; print(sorted(m for m in ('torch', 'transformers', 'torchaudio', 'sherpa_onnx', 'pyaudiowpatch', 'av') if m in sys.modules))"]` with `PYTHONPATH=src`.
    - Expected stdout: `[]`.

- [ ] **Step 6: Extend `tests/test_module_names.py`.**
  - The checked names are `*.py` stems in `src/wisper`, plus the names of its folders other than `__pycache__`.
  - Add `test_no_top_level_name_shadows_an_installed_package`: `names & set(importlib.metadata.packages_distributions())` is empty.

- [ ] **Step 7: Write `src/wisper/README.md`.** One line per current flat module and for `overlay/`, from the module docstrings and the analysis.

- [ ] **Step 8: Run the new tests.**
  - Command: `... -m pytest tests/test_layout.py tests/test_readmes.py tests/test_hooks.py tests/test_startup_imports.py tests/test_module_names.py -q -p no:cacheprovider`.
  - Expected: PASS. With empty `MIGRATED`, nothing is checked yet beyond `test_expected_name`, the hook, the imports and the names.

- [ ] **Step 9: Add to CI.** Add `tests/test_layout.py`, `tests/test_readmes.py`, `tests/test_hooks.py` and `tests/test_startup_imports.py` to the pytest list in `.github/workflows/tests.yml`.

- [ ] **Step 10: Run the full suite.** Expected: no failure, `7 skipped`. Note the passed count: it is the reference for M6.

- [ ] **Step 11: Commit.** Message: `test: guard the atomic layout (one definition per file, READMEs, hooks, light startup)`.

### Task 2: `shared/`

**Source → destination** (M1 adds `free_models.py`, `api_key.py`, `logging_setup.py`, `instance.py`, `html_clipboard.py`):

| Source | Destination |
|---|---|
| `meeting_store.user_data_dir`, `meeting_store.write_json` | `shared/files/user_data_dir.py`, `shared/files/write_json.py` (removed from `meeting_store.py`, which imports them from there) |
| `config.check_api_url`, `config.open_api` | `shared/http/check_api_url.py`, `shared/http/open_api.py` (removed from `config.py`, which imports them) |
| `free_models.py` | `shared/free_models/`: `constants.py` (`FALLBACK_STATUSES`, `MAX_FALLBACKS`, `CATALOG_TTL`, `MIN_COMPLETION_TOKENS`), `state.py` (`_lock`, `_catalog`, `_working`, imported by name: they are mutated in place, never rebound), `reset.py`, `_api_root.py`, `applies.py`, `_status.py`, `_is_free.py`, `free_models.py`, `call_with_fallback.py` |
| `api_key.py` | `shared/api_key/`: `_blob.py` (`class _Blob`), `_crypt.py`, `load_api_key.py`, `_write_key.py`, `save_api_key.py`, `save_summary_settings.py` |
| `logging_setup.py` | `shared/logging_setup.py` |
| `instance.py` | `shared/acquire_instance.py` |
| `html_clipboard.py` | `shared/html_clipboard/cf_html.py`, `shared/html_clipboard/copy_html.py` |
| `tray._RUN_KEY`, `tray._RUN_VALUE`, `tray.startup_enabled`, `tray.set_startup` | `shared/windows_startup/constants.py`, `startup_enabled.py`, `set_startup.py` (removed from `tray.py`, which imports them) |

**Importers to update:**
- `src`: `app.py`, `config.py`, `launcher.py`, `notes.py`, `meeting_store.py`, `meeting_capture.py`, `meeting_import.py`, `meeting_summary.py`, `meetings.py`, `model_process.py`, `rune_tray.py`, `settings.py`, `tray.py`.
- `tests`: every test importing these names.

**Patch table** (old → new):
- `free_models.open_api` → `wisper.shared.free_models.free_models.open_api`. If `call_with_fallback.py` also calls it, patch there too.
- `api_key._crypt` (the test aliases the module as `secrets`) → `wisper.shared.api_key.load_api_key._crypt` and `wisper.shared.api_key._write_key._crypt`.
- `api_key.load_api_key` → `wisper.shared.api_key.load_api_key.load_api_key`. Callers import it lazily or at module level; patch each importing module the test exercises.
- `logging_setup.setup_logging` → `wisper.shared.logging_setup.setup_logging`. `_serve` imports it lazily, so the module attribute is read at call time.
- `logging_setup.RotatingFileHandler` → `wisper.shared.logging_setup.RotatingFileHandler`.
- `instance.acquire_instance` → `wisper.shared.acquire_instance.acquire_instance`.
- `html_clipboard.copy_html` → `wisper.shared.html_clipboard.copy_html.copy_html`.
- `meeting_store.time.sleep` (`test_meetings.py`, read retry) is still read by `meeting_store.read_json`: no change. If the test also covers the write retry, add `wisper.shared.files.write_json.time.sleep`.
- `rune_tray.startup_enabled` / `rune_tray.set_startup`: unchanged, because `rune_tray.py` still imports them by name.

- [ ] Steps M1–M7. Commit message: `refactor(shared): split shared helpers into one definition per file`.

### Task 3: `config/`

**Source → destination** (M1 adds `config.py`):
- `config/config.py` holds `class Config` and its `__post_init__`. It is listed in `EXCEPTIONS` with the reason "dataclass and its validation".
- Also create `config/load_config.py`, `config/save_settings.py` and `config/save_config.py`.

**Importers:**
- `src`: `app.py`, `settings.py`, `free_models` files, `meeting_worker.py`, `shared/api_key/save_summary_settings.py` (lazy `save_config` import: keep it lazy).
- `scripts`: `scripts/build.py` (`load_config`), `scripts/benchmark_transcriber.py`.
- `tests`: test_app, test_cohere_transcriber, test_config, test_meeting_*, test_meetings*, test_minutes_style, test_model_process, test_settings_ui.

**Patch table:**
- `config.save_config` → `wisper.config.save_config.save_config`. The lazy import in `save_summary_settings` reads it at call time.

- [ ] Steps M1–M7. Commit message: `refactor(config): one definition per file`.

### Task 4: `engines/`

**Source → destination** (M1 adds `model_assets.py`, `transcriber.py`, `cohere_transcriber.py`, `model_process.py`):
- `engines/assets/`: `constants.py` (`PARAKEET_DIR`, `PARAKEET_FILES`, `COHERE_MODELS`, `COHERE_FILES`), `cohere_dir.py`, `validate_model.py`.
- `engines/parakeet/`: `load_sherpa.py`, `sherpa_has_cuda.py`, and `transcriber/` holding `transcriber.py` (`class Transcriber`) plus `init.py`, `loaded.py` (property), `load.py`, `unload.py`, `_build.py` (staticmethod), `_result.py`, `transcribe.py`, `transcribe_timed.py`.
- `engines/create_transcriber.py`.
- `engines/cohere/`:
  - `cohere_transcriber/`: `cohere_transcriber.py` (`class CohereTranscriber`, keeps `backend = "cohere"`), `init.py`, `loaded.py` (property), `load.py`, `unload.py`, `transcribe.py`, `transcribe_timed.py`, `_run.py`;
  - `_torchaudio_ready.py`, `_words.py`.
- `engines/model_process/`: `_serve.py`, `model_process.py` (`class ModelProcess`), `init.py`, `loaded.py` (property), `_receive.py`, `resume.py`, `preload.py`, `load.py`, `_load.py`, `transcribe.py`, `transcribe_timed.py`, `_request.py`, `unload.py`.
- **Hook:** `git mv hooks/hook-wisper.cohere_transcriber.py hooks/hook-wisper.engines.cohere.py`.

**Importers:**
- `src`: `app.py`, `config/config.py`, `settings.py`, `meeting_worker.py` (lazy `load_sherpa`, `create_transcriber` and `model_assets` imports: keep them lazy).
- `scripts`: `scripts/build.py`, `scripts/download_model.py`, `scripts/benchmark_transcriber.py`.
- Docs: `docs/cohere.md`, which names `src/wisper/model_assets.py`.
- `tests`: test_cohere_transcriber, test_transcriber, test_device_selection, test_download_model, test_meeting_model_choice, test_model_process, test_desktop.

**Patch table:**
- `transcriber.create_transcriber` → `wisper.engines.create_transcriber.create_transcriber`. Both `_serve` and `run_meeting` import it lazily.
- `transcriber.Transcriber` → `wisper.engines.create_transcriber.Transcriber`.
- `transcriber.sherpa_has_cuda` → `wisper.engines.parakeet.transcriber.load.sherpa_has_cuda`, because `load` reads it.
- `Transcriber._build` (`patch.object` on the class): import the class from its new path; nothing else changes.
- `cohere_transcriber.CohereTranscriber` → `wisper.engines.cohere.cohere_transcriber.cohere_transcriber.CohereTranscriber`. `create_transcriber` imports it lazily.
- `model_process._serve` → `wisper.engines.model_process._load._serve`, because `_load` passes it as `target=`.

- [ ] **Extra step before M6.** Run `... -m pytest tests/test_hooks.py -q`. Expected: PASS. This proves the renamed hook names `wisper.engines.cohere`.
- [ ] Steps M1–M7. Commit message: `refactor(engines): one definition per file; hook follows the Cohere package`.

### Task 5: `dictation/`

**Source → destination** (M1 adds `orchestrator.py`, `audio_capture.py`, `hotkey.py`, `injector.py`):
- `dictation/orchestrator/`:
  - `constants.py`: `_WAKE`, `_NOTE_RE`, `_NOVA_PREFIX_RE`, `_SENTENCE_END`, `_CLAUSE_END`, `_MIN_REST_SEC`, `_STABLE_TAIL_SEC`. Keep their comments.
  - `orchestrator.py`: `class Orchestrator`, with the docstring kept.
  - `init.py`.
  - `tokens/`: `_joined.py`, `_spoken_until.py`, `_between.py`.
  - `capture/`: `on_press.py`, `on_release.py`, `cancel.py`, `_join_partial.py`, `_partial_loop.py`.
  - `chunking/`: `_tick_partial.py`, `_tick_sentences.py`, `_sentence_cut.py`, `_word_gap_cut.py`, `_completed_phrase.py`, `_quietest_split.py`, `_settle.py`.
  - `text/`: `_decode.py`, `_commit_chunk.py`, `_commit.py`, `_preview.py`, `_continued.py`.
  - `routing/`: `_route.py`.
- `dictation/audio_capture/`: `audio_capture.py`, `init.py`, `_on_frames.py`, `_callback.py`, `_discard_before.py`, `snapshot.py`, `_drain.py`, `start.py`, `stop.py`.
- `dictation/hotkey/`: module constants from lines 1–22 go to `constants.py`; plus `hotkey_listener.py`, `init.py`, `_dispatch.py`, `_handle_blocking.py`, `start.py`, `stop.py`.
- `dictation/text_injector.py`: the whole `TextInjector`, listed in `EXCEPTIONS` as "small class: every method ≤ 5 lines".

**Importers:**
- `src`: `app.py`.
- `tests`: test_orchestrator and test_routing (they import `_between`, `_NOTE_RE`, `_NOVA_PREFIX_RE` from their new files), test_audio_capture, test_injector, test_desktop.

**Patch table:**
- `audio_capture.sd.InputStream` → `wisper.dictation.audio_capture.start.sd.InputStream`. It patches the attribute on the `sounddevice` module, so the effect is global either way.

- [ ] Steps M1–M7. Commit message: `refactor(dictation): one definition per file`.

### Task 6: `notes/`

**Source → destination** (M1 adds `notes.py`):
- `notes/constants.py`: the colours and `_MONTHS`.
- `notes/_action_label.py`, `notes/stamp.py`.
- `notes/note_manager/`:
  - `note_manager.py`, `init.py`.
  - `storage/`: `_load.py`, `_save.py`, `_save_edit.py`, `_delete.py`.
  - `api/`: `on_note.py`, `open_window.py`, `edit.py`, `delete.py`, `public_items.py`.
  - `window/`: `_open_or_refresh.py`, `_build_window.py`, `_refresh_list.py`, `_note_row.py`, `_render_read_mode.py`, `_start_edit.py`, `_copy.py`.

**Importers:**
- `src`: `app.py`.
- `tests`: test_notes_publish, test_desktop.

**Patch table:**
- `notes.messagebox.showerror` → `tkinter.messagebox.showerror`. It is the same object, so the patch is global and needs no path.
- `NoteManager._open_or_refresh` on an instance: unchanged.

- [ ] Steps M1–M7. Commit message: `refactor(notes): one definition per file`.

### Task 7: `launcher/`

**Source → destination** (M1 adds `launcher.py`):
- `launcher/constants.py`: the colours, `_DEFAULT_LLM`, `_LLM_TIMEOUT`.
- `launcher/_extract_commands.py`: its nested `_parse_item` stays inside it.
- `launcher/_call_llm.py`: its nested `post` stays inside it.
- `launcher/app_launcher/`:
  - `app_launcher.py`, `init.py`.
  - `storage/`: `_llm.py` (property), `_apps.py` (property), `_load.py`, `_save.py`.
  - `api/`: `handle.py`, `open_window.py`, `public_state.py`, `add_app.py`, `remove_app.py`, `save_llm.py`, `_show.py`, `_run.py`.
  - `window/`: `_open_window.py`, `_build_window.py`, `_build_llm_section.py`, `_build_apps_section.py`, `_refresh_app_list.py`, `_remove_app.py`.

**Importers:**
- `src`: `app.py`, `settings.py`.
- `tests`: test_extract_commands, test_launcher_ui, test_free_models, test_desktop, test_settings_ui.

**Patch table:**
- `launcher.open_api` → `wisper.launcher._call_llm.open_api`.
- `launcher.messagebox.showerror` → `tkinter.messagebox.showerror`.

- [ ] Steps M1–M7. Commit message: `refactor(launcher): one definition per file`.

### Task 8: `settings/`

**Source → destination** (M1 adds `settings.py`):
- `settings/constants.py`: `SECTIONS`, `CHOICES`, `LABELS`, `NOTES`, `ASSISTANT`, `SAVED`.
- `settings/model_statuses.py`.
- `settings/settings_window/`: `settings_window.py`, `init.py`, `open_window.py`, `public_state.py`, `save.py`, `_apply.py`, `_open.py`, `_choose_folder.py`, `close.py`, `_save.py`.

**Importers:**
- `src`: `app.py`.
- `tests`: test_settings_ui, test_meeting_ui, test_app.

**Patch table:**
- `settings.SettingsWindow` → `wisper.settings.settings_window.settings_window.SettingsWindow`.
- `settings.load_api_key` → patch it in each of `wisper.settings.settings_window.public_state`, `._apply` and `._save` that the test exercises. Grep which of them read `load_api_key`.
- `settings.save_summary_settings` → `wisper.settings.settings_window._apply.save_summary_settings`, and `._save` if that file reads it.

- [ ] Steps M1–M7. Commit message: `refactor(settings): one definition per file`.

### Task 9: `meetings/manager/` (creates the `meetings` package)

`meetings.py` and the new `meetings/` package cannot coexist, so this task moves `meetings.py` first.

**Source → destination** (M1 adds `meetings.py`):
- `meetings/manager/constants.py`: `PREFLIGHT_NOTICE`.
- `meetings/manager/stand_ins/`: `_var.py`, `_tree.py`, `_text.py`, `_book.py`, `_button.py`, `_window.py`. Each is listed in `EXCEPTIONS` as "small stand-in widget class".
- `meetings/manager/meeting_manager/`:
  - `meeting_manager.py`, `init.py`.
  - `core/`: `directory.py`, `recording.py` (property), `_error.py`, `_background.py`, `_tick.py`, `_finish_activity.py`, `save_pending.py`, `close.py`.
  - `rune/`: `_ask.py`, `_answer.py`, `_dismiss.py`, `_publish.py`, `handle.py`, `_preflight_rune.py`, `_edit_rune.py`, `_name_rune.py`, `_translate_rune.py`, `_show_translation_rune.py`.
  - `window/`: `open_window.py`, `toggle_recording.py`, `_open.py`, `_parent.py`, `_attach.py`, `_summary_modified.py`, `_hide.py`, `_refresh_list.py`, `_select.py`, `_refresh_selected.py`.
  - `recording/`: `_preflight.py`, `_start_recording.py`, `_stop_recording.py`, `_resume.py`, `_launch.py`, `_cancel.py`, `_import.py`.
  - `review/`: `_selected_segment.py`, `_editable.py`, `_listen.py`, `_edit.py`, `_name_speaker.py`, `_delete.py`, `_delete_now.py`.
  - `minutes/`: `_generate.py`, `_generate_from.py`, `_approve_minutes.py`, `_save_summary.py`, `_copy.py`, `_export.py`.
  - `translation/`: `_translate.py`, `_start_translation.py`, `_show_translation.py`.

**Importers:**
- `src`: `app.py` (lazy `MeetingManager` import).
- `tests`: test_meetings, test_meeting_ui, test_meetings_rune, test_app.

**Patch table:**
- `meetings.MeetingManager` → `wisper.meetings.manager.meeting_manager.meeting_manager.MeetingManager`.
- `meetings.MeetingRecorder` → every reader among `recording/_start_recording`, `recording/_preflight`, `rune/_preflight_rune`. Grep for the readers.
- `meetings.devices` → `recording/_preflight` and `rune/_preflight_rune`.
- `meetings.filedialog.askopenfilename` / `.asksaveasfilename` → `tkinter.filedialog.askopenfilename` / `.asksaveasfilename`, a global patch.
- `api_key.load_api_key` and `html_clipboard.copy_html` (lazy in `_generate`, `_copy`…): already moved in Task 2. Keep the imports lazy.
- Instance patches (`_background`, `_launch`, `_error`, `_show_translation`, `_approve_minutes`, `_start_recording`, `_preflight`, `resources`): unchanged.

- [ ] Steps M1–M7. Commit message: `refactor(meetings): split MeetingManager into one method per file`.

### Task 10: `meetings/` store, voices, speaker models, capture

**Source → destination** (M1 adds `meeting_store.py`, `meeting_models.py`, `meeting_capture.py`):
- `meetings/store/`: `read_json.py`, `read_meeting.py` (its nested `number` stays inside), `create_meeting.py`, `meetings.py`, `delete_meeting.py`, `local_audio.py`, `recover_meeting.py`, `edit_segment.py`.
- `meetings/voices/`: `normalized.py`, `match_voice.py`, `enrollment_vectors.py`, and `voice_profiles/` (`voice_profiles.py`, `init.py`, `load.py`, `remember.py`).
- `meetings/speaker_models/`: `constants.py` (`DIRECTORY`, `EMBEDDING_MODEL`, `FILES`), `validate_speaker_models.py`.
- `meetings/capture/`:
  - `devices.py`;
  - `track_writer/`: `track_writer.py`, `init.py`, `append.py`, `close.py`;
  - `meeting_recorder/`: `meeting_recorder.py`, `init.py`, `_save.py`, `start.py`, `_write_loop.py`, `stop.py`, `_finish.py`, `check.py`.

**Importers:**
- `src`: `meetings/manager/**`, `meeting_import.py`, `meeting_worker.py`, `meeting_summary.py` (lazy store imports: keep them lazy), `shared/logging_setup.py` (if it imports `user_data_dir`, it already points to `shared`), `settings/model_statuses.py` (lazy `DIRECTORY`).
- `scripts`: `scripts/download_meeting_models.py`.
- `tests`: test_meetings, test_meeting_import, test_meeting_streaming, test_meetings_rune, test_meeting_ui, test_speaker_matching.

**Patch table:**
- `meeting_store.time.sleep` → `wisper.meetings.store.read_json.time.sleep`.
- `meetings.MeetingRecorder` / `meetings.devices` (patched in the manager files since Task 9): the manager files now import from `wisper.meetings.capture…`, and the patch targets stay the manager files.

- [ ] Steps M1–M7. Commit message: `refactor(meetings): store, voices, speaker models and capture, one definition per file`.

### Task 11: `meetings/` importing, worker, summary

**Source → destination** (M1 adds `meeting_import.py`, `meeting_worker.py`, `meeting_summary.py`):
- `meetings/importing/`:
  - `constants.py`: `TEXT_FORMATS`, `MEDIA_FORMATS`, `FILE_TYPES`, `TEXT_LIMIT`, `STAMP`.
  - `_check_cancel.py`, `_seconds.py`, `_read_text.py`, `_named_text.py`, `_subtitles.py`, `_paragraphs.py`, `_transcript.py`.
  - `_media.py`: its nested `check_space` and `append` stay inside.
  - `import_meeting.py`.
- `meetings/worker/`:
  - `constants.py`: `SAME_VOICE`, `NEW_VOICE`, `TIE_MARGIN`, with their comments.
  - `run_meeting.py`, `meeting_variant.py`.
  - `audio/`: `read_audio.py`, `audio16.py`, `audio_window.py`, `at_least_half_second.py`.
  - `voices/`: `speaker_for.py`, `collapse_overlaps.py`, `diarize_chunk.py`, `echo_pair.py`, `flag_echoes.py`.
  - `text/`: `trim_context.py`, `last_sentence.py`, `opens_with.py`, `continues.py`.
- `meetings/summary/`:
  - `constants.py`: `FRENCH_LABELS`, `_REQUIRED_LABELS`, `_DASH_RE`.
  - `request/`: `_request.py`, `_request_json.py`.
  - `minutes/`: `generate_minutes.py`, `follow_minutes.py`, `summary_sections.py`, `request_parts.py`, `transcript_text.py`, `validate_minutes.py`, `_validate_language.py`, `_tidy.py`, `_tidy_minutes.py`.
  - `render/`: `minutes_text.py`, `_key_points_label.py`, `minutes_html.py`.
  - `translation/`: `translate_minutes.py`, `_translation_parts.py`.

**Importers:**
- `src`: `app.py` (`run_meeting` for `--check-meeting`), `meetings/manager/**` (lazy `MEDIA_FORMATS`/`TEXT_FORMATS` and `run_meeting`: keep them lazy).
- `tests`: test_meeting_import, test_meeting_languages, test_meeting_streaming, test_meetings, test_meeting_ui, test_minutes_style, test_free_models, test_meeting_model_choice, test_speaker_matching.

**Patch table:**
- `meeting_import.TEXT_LIMIT` → every reader. `_read_text` probably reads it; grep for the others.
- `meeting_import.TrackWriter` → `wisper.meetings.importing._media.TrackWriter`.
- `meeting_worker.write_json` → `wisper.meetings.worker.run_meeting.write_json`, because the `save` closure reads it.
- `meeting_worker.audio_window` → patch it in `run_meeting`, `voices/diarize_chunk` and `voices/flag_echoes`. Patch only the readers on the path each test runs; when unsure, patch all three.
- `meeting_summary._request` → `wisper.meetings.summary.minutes.generate_minutes._request`.
- `meeting_summary._request_json` → `wisper.meetings.summary.request._request._request_json` and `wisper.meetings.summary.translation.translate_minutes._request_json`.
- `meeting_summary.open_api` → `wisper.meetings.summary.request._request_json.open_api`.
- **Spawn target:** `run_meeting` is now `wisper.meetings.worker.run_meeting.run_meeting`, in `app.py` and in `recording/_launch` (or wherever `_launch` imports it).

- [ ] Steps M1–M7. Commit message: `refactor(meetings): importing, worker and summary, one definition per file`.

### Task 12: `ui/`

**Source → destination** (M1 adds `ui_bridge.py`, `rune_tray.py`, `tray.py`, `tk_host.py`, `windows_ui.py`; remove `"overlay"` from `PENDING`):
- `ui/rune/`:
  - `find_ui_exe.py`;
  - `rune_ui/`: `rune_ui.py`, `init.py`, `start.py`, `send.py`, `stop.py`, `wait.py`, `_read.py`;
  - `rune_pill.py`: the whole `RunePill`, listed in `EXCEPTIONS` as "small class: every method ≤ 2 lines";
  - `rune_tray/`: `rune_tray.py`, `init.py`, `push.py`, `run_detached.py`, `refresh.py`, `stop.py`, `handle.py`, `_run_busy.py`.
- `ui/tk/`:
  - `tray_app/`: `_make_icon.py`, `tray_app.py`, `init.py`, `_toggle.py`, `_toggle_pause.py`, `_model_item.py`, `_choose_model.py`, `_toggle_startup.py`, `_quit.py`, `stop.py`, `run_detached.py`, `refresh.py`;
  - `tk_host/`: `tk_host.py`, `init.py`, `_run.py`, `schedule.py`, `close.py`, `join.py`;
  - `windows_ui/`: `window.py` (its nested `escape` stays inside), `text_area.py`, `scroll_form.py`;
  - `overlay/`:
    - `constants.py`: `_CHROMA` … `_BAR_PHASES` and the module's other constants;
    - `_screen_bottom_center.py`, `_lerp_color.py`, `_reduced_motion.py`, `_pill_layers.py`, `_composite.py`, `_make_morph_frames.py`, `_make_ambient_frames.py`;
    - `overlay_hud/`:
      - `overlay_hud.py`;
      - `build/`: `init.py`, `create_window.py`, `_build_pill.py`;
      - `api/`: `start.py`, `show.py`, `hide.py`, `update.py`, `processing.py`, `final.py`, `inserting.py`, `inserted.py`, `flash.py`, `schedule.py`, `close.py`;
      - `stages/`: `_on_show.py`, `_on_hide.py`, `_cancel_pending.py`, `_is_current.py`, `_set_mode.py`, `_on_update.py`, `_on_processing.py`, `_on_final.py`, `_present_final.py`, `_request_insertion.py`, `_maybe_insert.py`, `_finish_insertion.py`, `_maybe_complete.py`, `_stage_later.py`;
      - `animation/`: `_timer_precision.py`, `_on_destroy.py`, `_ensure_animation.py`, `_tick.py`, `_update_bars.py`, `_start_type.py`, `_update_text.py`, `_visible_text.py`.
  - `halo/`:
    - `_bitmap_header.py`, `_blend.py`: ctypes structures, listed in `EXCEPTIONS`;
    - `premultiplied_bgra.py`;
    - `halo_window/`: `halo_window.py`, `init.py`, `update.py`, `hide.py`, `close.py`.
- Delete `src/wisper/overlay/`.
- Update `hiddenimports` in `Nova.spec` and `NovaDebug.spec` to `wisper.ui.tk.overlay.overlay_hud.overlay_hud`.

**Importers:**
- `src`: `app.py`, `settings/settings_window/*` (lazy `startup_enabled`/`set_startup` already in `shared` since Task 2), `meetings/manager/**` (`window`, `text_area`).
- `tests`: test_ui_bridge, test_rune_tray, test_tray, test_tk_host, test_overlay_flash, test_overlay_motion, test_app, test_launcher_ui.

**Patch table:**
- `test_overlay_motion.py` fixture `ui.time`: patch `time` in every overlay file that calls `time.perf_counter()`. Today's readers are `stages/_on_show` (or whichever holds line 364), `stages/_on_processing`, `stages/_on_final`, `stages/_present_final` and `stages/_maybe_insert`. Grep `time.perf_counter` under `ui/tk/overlay` and patch each hit with a loop over the module list.
- `ui._reduced_motion` → the reader, `stages/_on_show` (`self._reduced_motion = _reduced_motion()`). Grep for other readers.
- `ui.HaloWindow` → `wisper.ui.tk.overlay.overlay_hud.build.create_window.HaloWindow`.
- `ui.ctypes.windll` `user32` / `winmm` → `ctypes.windll`, a global patch.
- `rune_tray.startup_enabled` / `rune_tray.set_startup` → patch every reader among `rune_tray/push.py` and `rune_tray/handle.py`.
- `tray.TrayApp` → `wisper.ui.tk.tray_app.tray_app.TrayApp`.
- `test_ui_bridge` uses `tests/fake_ui.py` by path: no change.

- [ ] Steps M1–M7. Commit message: `refactor(ui): Rune bridge and tkinter interface, one definition per file`.

### Task 13: `startup/` and `app.py`

**Source → destination** (M1 adds nothing: `app.py` stays and is listed in `EXCEPTIONS`):
- `startup/constants.py`: `MODELS`.
- `startup/_model_config.py`, `startup/_model_key.py`, `startup/_root.py`.
- `startup/main.py`, with `def main() -> int`:
  - parses the arguments;
  - computes `root = _root()` once and passes it on. Today's repeated calls return the same path, since nothing changes the working directory;
  - sets up logging and the config;
  - builds `ModelProcess` with today's startup error box;
  - calls `check_audio(args.check_audio, transcriber) -> int` from `startup/check_audio.py` when asked;
  - acquires the instance;
  - calls `check_meeting(path, root, cfg, instance) -> int` from `startup/check_meeting.py` when asked;
  - otherwise returns `NovaApp(cfg, cfg_path, root, transcriber, instance).run()`.
- `startup/nova_app/`:
  - `nova_app.py`: `class NovaApp`, whose state lives on `self`: `cfg`, `cfg_path`, `root`, `transcriber`, `instance`, `listening`, `paused`, `meeting_active`, `quitting`, `resource_lock`, `shutdown_done`, `ui`, `tk_host`, `overlay`, `schedule_tk`, `notes`, `launcher`, `orch`, `hotkey`, `settings`, `meetings_manager`, `tray`.
  - `init.py`: stores the arguments and sets the flags.
  - `build/`: `_build_ui.py` (Rune or tkinter; returns `False` after the "did not start" message box), `_build_features.py` (notes, launcher, orchestrator, hotkey), `_build_windows.py` (overlay window, meetings, settings, tray).
  - `events/`: `on_ui_event.py`, `guarded_press.py`, `guarded_release.py`, `on_toggle.py`, `on_pause_toggle.py`, `resources.py`, `apply_config.py`, `model_available.py`, `on_model.py`, `announce_ready.py`.
  - `lifecycle/`: `run.py` (start the background thread, the UI loop, the shutdown sequence and `os._exit(0)` with `tk_host`, as today), `_start_background.py`, `on_quit.py` (its nested `begin`/`finish`/`failed` stay inside).
  - Each former closure becomes a method. A `nonlocal x` becomes `self.x`.
- `app.py`: `mp.freeze_support()` under `__main__`, `from wisper.startup.main import main`, and `raise SystemExit(main())` under `__main__`.

**Importers:**
- `tests`: test_app.

**Patch table** (test_app):
- `app._root` → `wisper.startup.main._root`.
- `app.sys` → `wisper.startup.main.sys`.
- `app.setup_logging` and `app.ModelProcess` → `wisper.startup.main`.
- `OverlayHUD`, `AudioCapture`, `TextInjector`, `Orchestrator`, `HotkeyListener`, `find_ui_exe`, `RuneUI` → the `build/` file that reads each one.
- The lazy imports `acquire_instance`, `SettingsWindow`, `TrayApp`, `MeetingManager` already point to their Task 2/8/9/12 paths.
- Callbacks captured from the `TrayApp` keyword arguments are now bound methods: no test change beyond the patch paths.

- [ ] **Extra test (in M1).** Add `test_top_level_holds_only_the_entry_point` to `tests/test_layout.py`: the `*.py` files directly in `src/wisper` are exactly `{"__init__.py", "app.py"}`. After Tasks 2–12 it already passes; it guards against new flat modules from now on. The failing test for this task is `test_one_definition_per_file` once `startup/` exists half-split, so M1 instead adds an assertion to `test_layout.py` that `app.py` defines no function: `[n for n in ast.parse(app.py).body if isinstance(n, ast.FunctionDef)] == []`. Expected before the move: FAIL (`_model_config`, `_model_key`, `_root`, `main`).
- [ ] **Extra step before M6.**
  - Write `scratchpad/check.wav`: 1 s of a 440 Hz tone, 16 kHz mono PCM16, using the `wave` stdlib.
  - Run `uv run --extra cohere --extra meetings python src/wisper/app.py --check-audio <scratchpad>/check.wav`.
  - Expected: exit code 0 and `nova.log` ends with `Audio check (cohere)`. A Parakeet line is acceptable only if the Parakeet model is installed.
- [ ] Steps M1–M7. Commit message: `refactor(startup): app wiring as NovaApp, one method per file`.

### Task 14: Rust structure test, `protocol/`, `theme/`, `lens/`, `win_icons/`, `widgets/`

**Files:**
- Create: `tests/test_rust_layout.py`, `ui/src/README.md`, folders `ui/src/protocol/`, `theme/`, `lens/`, `win_icons/`, `widgets/`
- Modify: `ui/src/main.rs` (mod lines), `ui/src/notes.rs`, `apps.rs`, `settings.rs`, `meetings.rs`, `dialogs.rs` (they use the moved widgets), `tests/test_readmes.py` (`ROOTS` adds `ui/src`), `.github/workflows/tests.yml`

**Interfaces:**
- Produces:
  - `tests/test_rust_layout.py`: `RUST_PENDING: set[str]` (top-level `.rs` files and folders of `ui/src` not yet split; Tasks 15–16 empty it), `RUST_EXCEPTIONS: dict[str, str]`.
  - Module paths: `crate::protocol::{In, Out, parse_line, emit, …}`, `crate::theme::…`, `crate::widgets::{button, icon_button, switch}`, icons in `crate::widgets::constants`.

- [ ] **Step 1: Write `tests/test_rust_layout.py`.**
  - `test_one_item_per_rust_file`: for each `.rs` under `ui/src` not in `RUST_PENDING`, `tests.rs` and `RUST_EXCEPTIONS`:
    - count lines matching `^(pub(\([a-z]+\))? )?(fn|struct|enum|impl|macro_rules!)\b`, and assert ≤ 1;
    - `mod.rs` holds only `mod`/`use` lines, attributes and comments;
    - `constants.rs` holds no `fn`.
  - Initial values:
    - `RUST_PENDING`: `{"main.rs", "pill.rs", "tray.rs", "notes.rs", "apps.rs", "settings.rs", "meetings.rs", "dialogs.rs", "settings_sample.json"}`, minus anything this task creates;
    - `RUST_EXCEPTIONS`: `protocol/in_msg.rs` and `protocol/out_msg.rs` ("exhaustive enums"), `theme/colors.rs` ("colors! macro and its 33 colours"), `lens/glass.rs` ("Compositor trait impl"), `win_icons/exe_icon_rgba.rs` ("one unsafe GDI sequence"), and each `cfg(windows)`/`cfg(not(windows))` pair file.
  - Add `ui/src` to `ROOTS` in `tests/test_readmes.py`. The readme test skips `RUST_PENDING` entries.
- [ ] **Step 2: Check that the test fails.** Run `... -m pytest tests/test_rust_layout.py tests/test_readmes.py -q`. Expected: FAIL, because `ui/src/README.md` is missing.
- [ ] **Step 3: Split the five modules.**
  - One file per item, `mod.rs` per folder, `tests.rs` per folder holding the module's existing tests.
  - Widened privacy (`pub(crate)`) only where another file now needs the item.
  - `widgets/` takes `button` and `icon_button` from `notes.rs`, `switch` from `settings.rs`, and the `COPY`/`PENDING`/`TRASH` icons (into `widgets/constants.rs`).
  - Fix the `include_bytes!` and `include_str!` paths.
- [ ] **Step 4: Write the READMEs.** Write `ui/src/README.md` and one README per new folder.
- [ ] **Step 5: Build and test Rust.** Run `cargo test` in `ui/`. Expected: 41 tests pass, the same count as before. Then run `cargo build --release`. Expected: success.
- [ ] **Step 6: Run the Python suite.** Run the Python test command. Expected: no failure.
- [ ] **Step 7: Add to CI.** Add `tests/test_rust_layout.py` to the CI list.
- [ ] **Step 8: Commit.** Message: `refactor(ui-rust): protocol, theme, lens, icons and shared widgets, one item per file`.

### Task 15: Rust `pill/`, `tray/`, `main.rs`

- [ ] **Step 1: Mark pending.** Remove `pill.rs`, `tray.rs` and `main.rs` from `RUST_PENDING`. Run the Rust layout test. Expected: FAIL on those files.
- [ ] **Step 2: Split `pill.rs` into `pill/`.**
  - `constants.rs`;
  - `phase/`: `phase.rs` for the enum, and one file per `impl` method;
  - `now.rs`, `shape_width.rs`;
  - `pill/`: the struct, its `Default` impl, and one file per method;
  - `beam_color.rs`, `beam.rs`, `view.rs`, `poll.rs`, `apply_visibility.rs`, `pill_overlay.rs`, `send.rs`, `preview_view.rs`, `preview.rs`, `preview_init.rs`;
  - `progress.rs` under `#[cfg(test)]`;
  - `tests.rs`.
- [ ] **Step 3: Split `tray.rs` into `tray/`.** Files: `menu.rs`, `icon.rs`, `create.rs`, `tests.rs`.
- [ ] **Step 4: Split `main.rs`.**
  - `main.rs` keeps the `mod` lines and `fn main`.
  - New `dispatcher/` holds `dispatcher.rs` (the struct) and `handle.rs` (the exhaustive match, listed in `RUST_EXCEPTIONS`).
  - Also `glass.rs`, `spec.rs`, and `constants.rs` (`FONTS`, `TOOLING_FLAGS`, with the font paths corrected).
- [ ] **Step 5: READMEs, then tests and build.** Write the READMEs. Then `cargo test` (expected: same count) and `cargo build --release` (expected: success). Then the Python suite.
- [ ] **Step 6: Commit.** Message: `refactor(ui-rust): pill, tray and entry point, one item per file`.

### Task 16: Rust windows (`notes/`, `apps/`, `settings/`, `meetings/` with `dialogs/`)

- [ ] **Step 1: Mark pending.** Empty `RUST_PENDING` except `settings_sample.json`, which moves into `settings/` with its `include_str!` paths fixed. Run the Rust layout test. Expected: FAIL.
- [ ] **Step 2: Split each window into a folder.**
  - Each folder holds the state struct and its `Default`, one file per method, one file per view helper, `view.rs`, `sample.rs`, `PREVIEW_SCENES` in `constants.rs`, and `tests.rs`.
  - `dialogs.rs` moves to `meetings/dialogs/`, with one builder per file plus `overlay.rs`, `import_button.rs` and `export_button.rs`.
- [ ] **Step 3: READMEs, then tests and build.** Write the READMEs. Then `cargo test` (expected: 41 tests pass) and `cargo build --release` (expected: success). Then the Python suite.
- [ ] **Step 4: Commit.** Message: `refactor(ui-rust): windows and meeting dialogs, one item per file`.

### Task 17: Entry docs and final verification

**Files:**
- Create: `AGENTS.md`, `CLAUDE.md`
- Modify: `README.md` (Project Structure section and the dev commands, which stay valid), `docs/cohere.md` (paths, if Task 4 left any)

- [ ] **Step 1: Write `AGENTS.md`.**
  - Where to start: `src/wisper/README.md` for Python, `ui/src/README.md` for the interface.
  - The rules from Global Constraints, in short.
  - How to add a function: a new file, attached in its class file when it is a method, listed in its folder README.
  - Patch where a name is read.
  - The test command, `cargo test` in `ui/`, and `scripts/build.py` with `--tk`.
- [ ] **Step 2: Write `CLAUDE.md`.** It contains exactly `@AGENTS.md`.
- [ ] **Step 3: Update `README.md`.** Replace the "Project Structure" tree with a pointer to `AGENTS.md` and the two root READMEs.
- [ ] **Step 4: Run the Python suite.** Expected: no failure, `7 skipped`. Then run `cargo test` in `ui/`.
- [ ] **Step 5: Build the Rune variant.**
  - Run `uv run --extra cohere --extra meetings --extra dev python scripts/build.py --link-models`. Expected: `dist/Nova/Nova.exe` and `dist/Nova/nova-ui.exe` exist.
  - Run `dist/Nova/Nova.exe --check-audio <scratchpad>/check.wav`. Expected: exit code 0, and `dist/Nova/nova.log` contains `Audio check (cohere)`.
- [ ] **Step 6: Build the tkinter variant.** Run the same with `--tk`. Expected: `dist/NovaTk/` with no `nova-ui.exe`, and the same `--check-audio` result.
- [ ] **Step 7: Commit.** Message: `docs: AGENTS.md and README point agents to the folder READMEs`.
- [ ] **Step 8: Report to the user.**
  - Passed count, Rust test count, both smoke results.
  - The stale module names left in `docs/architecture.svg` (not edited: generated drawing).
  - The out-of-scope drift: 8 test files not in CI, `__version__`.
