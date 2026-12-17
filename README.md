# Nova Local Push-to-Talk Dictation

**Nova** is a lightweight Windows desktop app that transcribes your voice and types the result wherever your cursor is. Hold a key, speak, release the text appears. No cloud, no subscription, no internet required.

![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Model](https://img.shields.io/badge/model-Cohere%20Transcribe%202%20Nano-orange)

---

## Overview

Nova dictates locally with **Cohere Transcribe 2 Nano** by default (better French punctuation; CPU PyTorch, the GPU only with a CUDA build of PyTorch). **Parakeet-TDT 0.6B v3 INT8** is the local fallback if Cohere cannot load, and **Transcribe 2 (2B)** is optional; both can be picked from the tray **Model** menu. It integrates into Windows as a system tray app with a glass pill HUD that animates when you speak.

The meeting workflow records
the microphone and Windows playback separately and transcribes completed 10-second
batches during recording, using local Transcribe 2.0 and speaker models. A configurable
text API can prepare reviewed meeting minutes during the meeting, reusing completed
sections at the end. Existing Teams transcripts (VTT/DOCX), TXT/SRT files and long
audio/video recordings can also be imported from the meeting window to prepare
minutes. Dictation and transcripts automatically retain the spoken language; minutes
use the transcript’s dominant language. Once the minutes are finished, **Traduire le CR…**
creates a separate translation on request. See [meeting setup and usage](docs/meetings.md).

See [Cohere setup, CPU settings and measurements](docs/cohere.md). The transcription engines never send audio to an API. The optional App Launcher still uses its separately configured LLM, as documented below.

**Key capabilities:**

- **Push-to-talk** hold Right Ctrl to record, release to inject
- **Provisional preview** locally refreshed transcription in the overlay while you speak
- **Sentence-aware chunks** long dictations are transcribed while you speak and cut where the model ends a sentence (from its word timestamps), not at a fixed length or a hesitation; Cohere needs `torchaudio` for its word times (in the `cohere` extra), otherwise it splits at pauses
- **Universal injection** types into any focused window via `SendInput`
- **Offline dictation** audio is transcribed locally
- **Voice notes** capture ideas hands-free with `nova note <text>`
- **App launcher** open or close any app by voice via `nova open/close <app>`; "Nova" misheard as "Noval", "Novah" or "No va" still counts
- **Meetings** microphone and PC audio recorded separately and transcribed locally while you talk, with speakers identified; a sentence cut by a 10-second batch boundary is transcribed whole
- **System tray** toggle listening on/off, switch models, open Notes, Applications, Paramètres and meetings, or quit

---

## Requirements

| Component | Minimum |
|---|---|
| OS | Windows 10 / 11 (64-bit) |
| Python | 3.11+ (dev only) |
| RAM | 16 GB recommended for Nano on CPU; see measured usage in the Cohere guide |
| Disk | Nano weights ~0.92 GB, plus the Python/PyTorch runtime and optional models |
| Microphone | Any input device |

> **Note:** Nova injects text using `SendInput`. It cannot type into windows running with administrator privileges unless Nova itself is also run as administrator.

---

## Model

The optional [Cohere Transcribe 2 Nano](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) uses revision-pinned Transformers and local safetensors weights. Both Cohere variants support 14 languages including French, and `clean` / `verbatim` transcripts. They do not stream natively: the overlay is a periodically refreshed transcription of audio segments.

The fallback is **sherpa-onnx Parakeet-TDT 0.6B v3 INT8**, a quantized export of NVIDIA's [parakeet-tdt-0.6b-v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) optimized for CPU inference:

| Property | Value |
|---|---|
| Architecture | FastConformer-TDT |
| Parameters | 600M (INT8 quantized) |
| Sample rate | 16 kHz mono |
| Languages | English + 24 European languages |
| Inference | sherpa-onnx (ONNX Runtime) |

---

## Setup (Development)

### 1. Clone the repository

```bash
git clone https://github.com/Pedal0/nova-wisper.git
cd nova-wisper
```

### 2. Install dependencies

Nova uses [uv](https://github.com/astral-sh/uv) for dependency management.

```bash
pip install uv
# CPU (any PC):
uv sync --extra cohere --extra meetings --extra dev
# Or, to run Cohere on an NVIDIA GPU (CUDA PyTorch, about 2.5 GB more):
uv sync --extra cohere-gpu --extra meetings --extra dev
```

> `--extra cohere` installs PyTorch and the pinned Transformers implementation. `--extra cohere-gpu` installs the same with PyTorch's CUDA 12.8 build (GTX 900 to RTX 50 cards, a recent NVIDIA driver); use one or the other, and the same one in the build command. `--extra meetings` adds WASAPI recording and PyAV for local audio/video import. `--extra dev` adds build/test/benchmark tools. For Parakeet dictation alone, omit `--extra cohere` and set `backend: parakeet` in `config.yaml` (without it, Cohere fails to load and Nova falls back to Parakeet).

### 3. Download the model

```bash
uv run --extra cohere python scripts/download_model.py --model nano
uv run --extra cohere python scripts/download_model.py --model parakeet
# Optional larger model:
uv run --extra cohere python scripts/download_model.py --model 2.0
uv run python scripts/download_meeting_models.py
```

Downloads are explicit and resumable for Cohere. No downloads happen at application startup. Installed models live in `models/`:

```
models/
├── cohere-transcribe-2.0-nano/
├── cohere-transcribe-2.0/       # optional
└── sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/
    ├── encoder.int8.onnx
    ├── decoder.int8.onnx
    ├── joiner.int8.onnx
    └── tokens.txt
```

For manual Cohere downloads, follow the [file list](docs/cohere.md#manual-download). For Parakeet, download the archive from the [sherpa-onnx releases](https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models) and extract it into `models/`.

### 4. Run in development

```bash
uv run --extra cohere --extra meetings python src/wisper/app.py
```

---

## Build

The build script checks for the model, compiles the executable with PyInstaller, builds the Rune UI (`nova-ui.exe`: pill, tray and windows) with Cargo, and assembles the final `dist/` folder. The UI needs Rust from [rustup](https://rustup.rs); `ui/rust-toolchain.toml` selects the compiler.

```bash
# Rune interface, in dist/Nova:
uv run --extra cohere --extra meetings --extra dev python scripts/build.py
# tkinter interface only, in dist/NovaTk, for a PC where the Rune interface does not run:
uv run --extra cohere --extra meetings --extra dev python scripts/build.py --tk
```

Replace `--extra cohere` with `--extra cohere-gpu` in either command to pack CUDA PyTorch (Cohere on the GPU). The tkinter build has no `nova-ui.exe` and needs no Rust. A Rune build has no tkinter fallback: if `nova-ui.exe` does not start, Nova says so and quits (use the `--tk` build on that PC). `NOVA_UI=tk` starts the tkinter interface from a Rune build for testing.

**Output:**

```
dist/
└── Nova/
    ├── Nova.exe       ← standalone Windows application
    ├── nova-ui.exe    ← the Rune interface, started by Nova.exe
    ├── _internal/    ← packaged Python, PyTorch and runtime libraries
    ├── config.yaml   ← user-editable settings
    └── models/       ← installed local checkpoints
```

> If `models/` is missing, the script exits with an error and tells you to run `download_model.py` first.

To distribute Nova, copy the entire `dist/Nova/` folder. No Python installation is needed. The directory-based build avoids unpacking PyTorch at every launch. `--debug` produces `dist/NovaDebug/NovaDebug.exe`. Rebuilding preserves notes, launcher settings and your `config.yaml` values (new settings are added); the previous config is backed up as `config.yaml.bak`.

> **Upgrading from the single-file build:** the executable moved from `dist/Nova.exe` to `dist/Nova/Nova.exe`. If **Start with Windows** was enabled, untick and re-tick it once from the new executable, then delete the old `dist/Nova.exe`.

---

## Usage

Launch `dist/Nova/Nova.exe` (or `uv run --extra cohere --extra meetings python src/wisper/app.py` in dev). A blue icon appears in the system tray. The dictation model preloads in the background in a separate process. `nova.log` records application errors. While final transcription is running, new push-to-talk presses are ignored until it completes.

| Action | Result |
|---|---|
| Hold **Right Ctrl** | Starts recording; animated overlay appears at the bottom-center |
| Speak | The provisional text is refreshed when the local model returns a result |
| Release **Right Ctrl** | Overlay shows processing, final text, insertion and confirmation; text is injected immediately at the cursor |

The hotkey can be changed in `config.yaml` (see [Configuration](#configuration)).

---

## Voice Commands

Certain phrases are intercepted before text is injected and trigger built-in actions instead.

### Notes

Say **`nova note <your text>`** to capture an idea without injecting anything into the active window.

```
nova note call dentist tomorrow
nova note buy oat milk and bread
nova note the API key expires on the 15th
```

The note is saved instantly to `notes.json` (next to `Nova.exe`, or at the project root in dev) and the **Nova Notes** window opens automatically.

Saying **`nova note`** alone (no content) opens the notepad without saving.

The notepad lets you:
- **Copy** any note to the clipboard with one click
- **Edit** a note inline (confirm with **Ctrl+Enter**, cancel with **Escape**)
- **Delete** individual notes
- Re-open at any time via the system tray → **Notes**

### App Launcher

Say **`nova <command>`** (any phrase starting with "nova" that is not a note command) to open or close a desktop application using an LLM.

```
nova open Discord
nova close Chrome
nova lance Spotify
nova ferme le navigateur
```

Nova calls an OpenAI-compatible LLM API that interprets your intent and returns the app name and action. It works with **OpenAI**, **Ollama** (local models), and **OpenRouter**.

The speech models do not know the word "Nova" and sometimes write "Noval", "Novah", "Nauva" or "No va". Those variants count at the start of what you say, so the command still reaches the launcher; ordinary words such as "Nous", "Nouveau" or "Novembre" keep dictating.

#### Setup

1. Open **Paramètres → Assistant** from the system tray, or the **Réglages de l’assistant** button of the **Applications** window, and fill in:
   - **URL API compatible OpenAI (…/v1)** — e.g. `https://openrouter.ai/api/v1`, or `http://localhost:11434/v1` for Ollama. HTTPS is required except for a server on this PC.
   - **Identifiant du modèle** — e.g. `gpt-4o-mini` or `llama3`
   - **Clé API** — never shown again once saved; leave it empty to keep the stored key. A local server accepts any key.
2. Open **Applications** from the system tray and click **Ajouter une application** to pick an `.exe` or a shortcut (`.lnk`). Its name, which you can edit, is what you say after "nova ouvre". The list scrolls when it grows.

Settings are stored in `launcher.json` (next to `Nova.exe`, or at the project root in dev). The key is only sent to the configured server: redirects are refused. In the tkinter build (`--tk`), the tkinter App Launcher window holds both the apps and the assistant settings.

#### How it works

Nova sends the voice command and the list of registered app names to the LLM. The LLM returns a JSON object:

```json
{"app_name": "Discord", "action": "open"}
```

Nova requests JSON in the response text, including arrays for chained commands. It parses that text without using tool calls.

- **Open:** `os.startfile(path)`
- **Close:** `taskkill /f /im <exe_name>`

A brief overlay message confirms the action: *"Launching Discord..."* or *"Closing Discord..."*

If the API key is not configured or no apps are registered, the Applications window opens with an explanation instead of crashing.

---

## System Tray

Right-click the Nova icon in the taskbar notification area:

| Menu item | Description |
|---|---|
| **Listening: ON** | Click to disable the hotkey (no recording) |
| **Listening: OFF** | Click to re-enable the hotkey |
| **Model** | Parakeet or Cohere Transcribe (nano / 2.0). Switches live and saves the choice in `config.yaml`; loading is deferred while paused, listening is off or a meeting is active. Models not downloaded are greyed out |
| **Notes** | Opens the Nova Notes window |
| **Applications** | The apps `nova ouvre …` can launch; **Réglages de l’assistant** opens Paramètres → Assistant |
| **Paramètres** | General, dictation, meetings, models, summary API, command assistant (Assistant tab) and saved voices |
| **Enregistrer une réunion** | Microphone + Windows playback recording; changes to **Arrêter l’enregistrement** while recording |
| **Réunions enregistrées** | Review transcripts, correct speakers and prepare minutes for Outlook |
| **Pause (unload model)** | Cancels dictation and terminates its model process, releasing its memory |
| **Resume** | Re-enables dictation; the model loads on next use |
| **Quit** | Closes Nova |

The tray icon turns red during recording. See [meeting setup, local storage and validation limits](docs/meetings.md).

---

## Configuration

Edit `config.yaml` (next to `Nova.exe`, or at the project root in dev) to customize behavior. Changes take effect on next launch.

```yaml
hotkey: "right ctrl"        # push-to-talk key (hold to record)
partial_interval_sec: 0.7   # delay between previews (seconds)
backend: "cohere"           # cohere (default) | parakeet (also set by the tray Model menu)
cohere_model: "nano"        # nano | "2.0"
cohere_model_dir: ""        # empty selects the variant's default folder
language: "auto"            # detected from speech; no language selection needed
transcript_mode: "clean"    # clean | verbatim
num_threads: 4
fallback_to_parakeet: true
live_preview: true         # false: only decode at pauses and on release
device: "cuda"              # "cuda" (default, CPU fallback) | "cpu"
model_dir: "models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"
overlay_width: 380          # HUD width in pixels (minimum 380 for staged transcription)
inject_min_chars: 1         # minimum characters required to inject text
log_level: "INFO"           # "DEBUG" | "INFO" | "WARNING"
```

**CUDA support:** `device` defaults to `"cuda"` and each engine falls back to CPU on its own. `--extra cohere` installs the CPU build of PyTorch from PyPI, fast enough for Nano dictation; with `--extra cohere-gpu` (CUDA build of PyTorch), Cohere loads on the GPU in bfloat16. Parakeet stays on CPU unless a CUDA build of sherpa-onnx is installed: the PyPI wheel is CPU-only, and the INT8 model gains little on GPU. Set `device: "cpu"` to force CPU everywhere.

The model runs in a separate `Nova.exe` process (its log is `nova-engine.log`); Pause and model switches end that process. Old configs that set `model_dir` but no `backend` keep using Parakeet. With Cohere selected (the default), a load failure falls back to Parakeet only if `fallback_to_parakeet: true` and its model is installed; the log and overlay identify the fallback. Set it to `false` when benchmarking Cohere.

Legacy `language` and `meeting_language` values are migrated to `auto` when loading
the configuration. Settings offers no language selector for dictation, transcription
or initial minutes. Only an explicitly requested translation asks for a target language.

---

## Project Structure

See the [SVG architecture map](docs/architecture.svg) and the [audit and before/after measurements](docs/audit-2026-12-08.md).

```
nova/
├── src/wisper/
│   ├── app.py           # entry point
│   ├── orchestrator.py  # state machine: IDLE → CAPTURE → INJECT
│   ├── audio_capture.py # microphone recording
│   ├── transcriber.py   # Parakeet wrapper and backend selection
│   ├── cohere_transcriber.py # local Transformers adapter
│   ├── model_assets.py  # pinned checkpoints and required files
│   ├── injector.py      # text injection via pynput
│   ├── hotkey.py        # push-to-talk key listener
│   ├── notes.py         # voice note capture + notepad UI
│   ├── launcher.py      # app launcher/closer via LLM + settings UI
│   ├── overlay/         # tkinter dictation HUD (tkinter build, without nova-ui.exe)
│   ├── tray.py          # system tray icon
│   ├── config/          # configuration dataclass and YAML load/save
│   └── logging_setup.py
├── scripts/
│   ├── build.py         # build script (PyInstaller + asset assembly)
│   └── download_model.py
├── tests/               # unit tests (pytest)
├── Nova.spec            # PyInstaller spec
└── config.yaml
```

---

## License

MIT License see [LICENSE](LICENSE) for details.

Cohere Transcribe 2 / Nano weights are Apache 2.0. The optional **Parakeet-TDT 0.6B v3** weights are released by NVIDIA under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Downloaded model cards are retained with the weights. Meeting speaker models and their licenses are documented in [the meeting guide](docs/meetings.md).
