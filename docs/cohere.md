# Cohere Transcribe 2 in Nova

## Current scope

Parakeet stays the default engine. Nano is an opt-in engine for live push-to-talk
dictation, retaining the existing overlay, text injection, Notes, App Launcher and
pause/resume workflow; Parakeet remains the local fallback. Transcribe 2.0 can be
selected too, but it is slow on CPU. Both variants support the separate
[meeting recording and minutes workflow](meetings.md).
That workflow uses Transcribe 2.0 by default and processes 10-second batches during capture.

## Local setup

```powershell
uv sync --extra cohere --extra meetings --extra dev
uv run --extra cohere python scripts/download_model.py --model nano
uv run --extra cohere python scripts/download_model.py --model parakeet
uv run --extra cohere --extra meetings python src/wisper/app.py
```

Pick the engine in the tray **Model** menu: the choice is saved to `config.yaml`
(`backend` and `cohere_model`) and applied without restarting. Only downloaded
models can be selected. During a meeting, pause or Listening OFF, the choice is
saved and the engine preloads when dictation resumes. To install the optional 2B model, run the downloader with
`--model 2.0`. Keep `cohere_model_dir: ""` to automatically use the matching folder.
The legacy `model_dir` setting is the Parakeet path, including for fallback.

| Checkpoint | Weight file size | CPU dtype |
|---|---:|---|
| Nano (450M) | 912,147,414 bytes (~0.91 GB) | FP32 |
| Transcribe 2.0 (2B) | 4,294,823,566 bytes (~4.29 GB) | FP32 |

Both folders can coexist. Disk size is not RAM usage: FP32 weights take roughly
twice the checkpoint size in memory, plus the runtime and inference buffers.

The `cohere` extra uses a pinned Transformers source revision because the native
`cohere_asr_v2` implementation is not yet in a stable release. It needs Python
3.11 or newer and matching PyTorch wheels. No custom model code is downloaded or
executed by `from_pretrained`; both loaders use `local_files_only=True`.
Hub kernel downloads are explicitly disabled (`use_kernels=False`); attention
uses PyTorch's built-in SDPA implementation.
Only the explicit download script contacts Hugging Face. An incomplete model
produces an instruction to run that script. No Cohere account or API key is needed.

### Manual download

If your proxy requires browser authorization, download from the
[pinned Nano revision](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano/tree/5c711e69110b7a9759876fe2e1ad4d831ab7bdc8).
Keep this structure under the project root (or next to the packaged executable):

```text
models/cohere-transcribe-2.0-nano/
  model.safetensors                 # 912,147,414 bytes
  config.json
  generation_config.json
  processor_config.json
  tokenizer.json
  tokenizer_config.json
  special_tokens_map.json
  chat_template.jinja
  alignment_tokenizer/
    tokenizer.json
    tokenizer_config.json
```

Download the raw files rather than saving the HTML preview pages. The `assets`,
`tests` and `fp8_scales.safetensors` files are not needed for this runtime.

## CPU dictation settings

Reference PC: HP EliteBook 840 G8, i5-1145G7 (4 cores / 8 threads), 16 GB RAM,
Intel Iris Xe, Windows 11. Use CPU FP32; this processor has no native BF16 support.

```yaml
backend: cohere
cohere_model: nano
cohere_model_dir: ""
device: cpu
num_threads: 4
language: auto
transcript_mode: clean
partial_interval_sec: 2.0
live_preview: true
realtime_typing: true
silence_sec: 0.6
max_chunk_sec: 12
fallback_to_parakeet: true
```

Cohere has **no native streaming**. Nova refreshes the unfinished text
periodically and, from the word times Cohere returns with each preview (they need
`torchaudio`, part of the `cohere` extra), keeps every sentence the model ended once
two previews agree; the next window starts on a fresh sentence, so a hesitation no
longer splits a sentence. Without `torchaudio`, it splits at pauses as before. Only
the final combined text is injected on key release; the release decodes only the end
the last preview was unsure of. There is at most one inference at a time. The microphone stops as soon
as the key is released, even if an outstanding preview is slow. Finalization
waits for it and reuses its text if the remaining audio is identical (or only adds
digital silence after a silent ending); new presses during finalization
are ignored. Pause, Listening OFF and Quit cancel pending dictation.

For less CPU usage, set `live_preview: false`: phrases still appear after pauses,
but Nova does not repeatedly decode the unfinished tail. Increasing
`partial_interval_sec` also reduces CPU usage. `realtime_typing: false` disables
phrase commits; it does not disable previews (use `live_preview` for that).
Silence detection caps the configured threshold at 10% of the current segment's
RMS level, so low-volume speech is not repeatedly committed as silence.
Pauses are checked every 100 ms independently of preview frequency, including
pauses that ended while an earlier decode was running. The selected model preloads
asynchronously at startup and when active dictation resumes after a pause or meeting.

Committed audio frames are released before the next preview, rather than retained
until key release. Only unprocessed audio stays buffered. With
`realtime_typing: false`, the full recording is needed for the final decode.

Dictation and meetings automatically detect the spoken language and transcribe it
without translation. The settings window has no language selector; legacy forced
`language` and `meeting_language` settings migrate to `auto` on load. Detection can
be less reliable on clips shorter than four seconds. `transcript_mode: verbatim`
remains available. Clean mode removes disfluencies; it is model behavior, not a
separate LLM cleanup request. Meeting minutes use the dominant transcript language;
**Traduire le CR…** creates a separate translation of the finished document on request.

## Reproducible measurements

### Push-to-talk finalization (2026-12-09)

With Nano / CPU / four threads / automatic language / clean mode, two-second
previews and 12-second maximum chunks, a paced 24.015-second synthetic French
recording took **4.430 s before** and **1.061 s after** from key release to the final
transcript sink (about **76% less waiting**). Both transcripts retained all three
repeated passages word for word. A first post-change run, concurrent with the test
suite, measured 1.015 s; the 1.061 s confirmation ran without that suite.

The confirmation used 12 shorter decodes instead of eight longer ones, totaling
10.88 s of inference rather than 14.39 s. Cold process/model loading still takes
seconds (12.02 s in the confirmation); background preloading moves that work ahead
of the first dictation when startup has had time to finish. These are individual
local WAV replays, without microphone capture or Windows text injection, not a
guarantee of instantaneous transcription. Raw results and the local fixture replay
are under `build/dictation-latency-*.json` and `build/check_dictation_latency.py`.

The rebuilt Windows executable passed the same local Nano decoding path, eager
background loading, exact-preview reuse (one decode for preview plus release),
Settings/Meetings window opening, pause/resume and normal tray shutdown. Settings
has five tabs; the removed voice setup/filter modules are absent from the package.
Installed configuration values and personal-file hashes matched their pre-build
snapshots. These package checks opened no microphone.

### Automatic language

Automatic-language smoke check (2026-12-09): **Nano / clean** and **Transcribe 2.0 /
verbatim**, both configured with `language: auto`, correctly retained English and
French on two local synthetic clips (10.26 s and 11.15 s). The transcripts matched
the complete spoken sentences without translation. Clips used Windows Zira and
Hortense voices; Python network connections were disabled. This checks actual
model inference, not a mocked response, but does not qualify a physical microphone,
very short speech, mixed-language meetings or the minutes/translation API.

Install the `dev` extra and use the same WAV for each model:

```powershell
uv run --extra cohere --extra dev python scripts/benchmark_transcriber.py sample.wav --model nano
uv run --extra cohere --extra dev python scripts/benchmark_transcriber.py sample.wav --model 2.0
uv run --extra cohere --extra dev python scripts/benchmark_transcriber.py sample.wav --model parakeet
```

Each run reports load time, audio length, first/warm decode times, resident and
peak memory, output text, unload status and resident memory after unloading. Benchmarks disable fallback so a
missing Cohere model cannot silently measure Parakeet. Non-16 kHz WAVs are
resampled before timing inference. A single sample is a smoke test, not a French
WER benchmark or a guarantee of microphone accuracy.

### Reference PC results (2026-12-08)

Windows 11, Python 3.14.7, locked PyTorch 2.15.0+cpu, Transformers
5.28.0.dev0, sherpa-onnx 1.13.2; four CPU threads for Cohere, the existing two-thread
Parakeet setting, Cohere FP32 / French / clean.
Each row uses a fresh process and two decodes. Times include actual inference;
load time includes first imports. Memory is the process working set in MiB.

| Model | Audio | Load | First / warm decode | Peak RSS (load/decode) | RSS after unload |
|---|---:|---:|---:|---:|---:|
| Nano | 9.96 s | 15.08 s | 1.98 / 2.06 s | 2,256 MiB | 2,170 MiB |
| Nano | 23.70 s | 14.04 s | 5.07 / 4.88 s | 2,356 MiB | 2,182 MiB |
| Transcribe 2.0 | 9.96 s | 44.34 s | 26.54 / 9.07 s | 8,244 MiB | 8,385 MiB |
| Transcribe 2.0 | 23.70 s | 31.62 s | 24.18 / 23.97 s | 8,773 MiB | 8,381 MiB |
| Parakeet INT8 | 9.96 s | 3.36 s | 0.80 / 0.76 s | 932 MiB | 62 MiB |
| Parakeet INT8 | 23.70 s | 2.85 s | 1.89 / 2.11 s | 1,173 MiB | 64 MiB |

The two WAVs are `fr_fr-1765__row_000184.wav` and
`fr_fr-1735__row_000425.wav` from the pinned Nano repository's `tests/audio/`;
references are in `tests/samples.json`. Their SHA-256 hashes were checked against
that manifest. Nano's outputs match the model's published clean transcripts.
Nano preserved “Asunción”, “1537” and “Paraguay” better on the first clip; both
engines made errors on scientific names in the second.

Basic word-error rates (NFC normalization, case folding, `\w+` tokens, no number
normalization) are 4.17% / 11.48% for Nano, 4.17% / 6.56% for Transcribe 2.0,
and 33.33% / 9.84% for Parakeet.
Parakeet's first score is inflated by “quinze cent trente-sept” versus “1537”.
These two clips do not establish a general quality ranking. Raw measurements
are generated locally under `build/benchmark-*-fr*.json`.

### Memory cleanup (2026-12-08)

The pinned Cohere implementation accepts NumPy audio without librosa. Removing
librosa also removes its unused Numba/LLVM and scikit-learn stack. Benchmarks now
use SciPy for resampling; meetings declare SciPy explicitly. Sherpa's native
runtime loads only when diarization or Parakeet inference needs it. Transformers'
model-generation source modules are excluded from the Windows package.

On the 9.96-second fixture, Nano FP32 still peaks at about **2,247 MiB** after
cleanup: its weights dominate RAM. An isolated CPU FP16 experiment reached
**1,338 MiB**, with the same text on this fixture, but decoding took **17.4 s**
instead of **1.9 s**. FP32 remains the production default on this laptop.
The experiment is not a general quality evaluation.

The [audit report](audit-2026-12-08.md#comparatif-avant--après-nettoyage) records the
before/after buffer, excerpt, interface and package measurements. The
[architecture map](architecture.svg) shows the two inference processes and local
versus API flows.

For the lowest idle memory, **Pause** terminates the dictation model process;
resuming active dictation preloads it again. Meeting processing also terminates its worker when
finished or cancelled. `meeting_model: nano` offers the existing lower-memory
alternative to Transcribe 2.0 for meetings.

Transcribe 2.0 produced the same short transcript as Nano. On the long clip it
correctly recovered “immigrant à bec conique”, but still misspelled “Geospiza” and
“conirostris”. Its warm decode was 4.4–4.9 times slower than Nano, approximately
as long as the recording itself. These measurements favor Nano for interactive
dictation on this CPU; two clips are insufficient to judge general accuracy.

The 2.0 tests ran sequentially with socket connections/DNS blocked and the build
processes suspended. Only 3.4 GiB RAM was available initially, while FP32 weights
alone require 8.0 GiB. System page-file usage rose from 1.9 to 3.9 GiB across the
tests, so these are results under memory pressure, not an unconstrained speed
comparison. The first 10-second decode was particularly slow. The build resumed
after both tests.

With the real orchestrator and a WAV fed at recording speed (simulated microphone,
recording overlay/injection sinks), Nano produced these results after correcting
low-volume silence detection:

| Audio | First preview after press | Release to final text | Capture stop after release |
|---|---:|---:|---:|
| 9.96 s | 2.47 s | 1.80 s | <0.1 ms |
| 23.70 s | 2.52 s | 2.91 s | <0.1 ms |

Inference calls never overlapped. The short final transcript matched the whole-WAV
decode. The longer transcript retained scientific-name errors and introduced an
ellipsis at the chunk boundary. The 2-second interval is a delay **between** decodes,
so displayed previews were typically 3–4 seconds apart. This is usable periodic
feedback, not streaming text; Parakeet remains the faster CPU option.
These measurements exclude real microphone/device latency and Windows typing time.

**Pause memory:** inside one process, this PyTorch Windows build retains roughly
2.1 GiB RSS after the model is released (in-process benchmark). Nova therefore runs the
engine in a child process: Pause and tray model switches end that process, which
returns all of its memory to Windows. The UI process never imports PyTorch.
In the in-process benchmark, Parakeet returns to approximately 63 MiB after unload.
Two successive Nano unload/reload cycles preserved the transcript: unloading
took 0.20 / 0.19 s and reloading took 3.01 / 2.30 s. RSS after reloading was
2,272 / 2,254 MiB; these two cycles did not show model-sized memory accumulation.

Transcribe 2.0 also retained approximately 8.2 GiB RSS after unloading. This
measurement precedes process exit; it does not mean that the exited benchmark
continues to occupy RAM. Its preview cadence and repeated pause/resume cycles
have not been measured, unlike Nano's.

Nano's 9.96-second inference also passed with Python socket connections and DNS
resolution explicitly blocked. Both Cohere checkpoints are installed locally;
their weight files match these SHA-256 hashes:

```text
nano  4b59b6cec716eb988ac7e2e519293d42c5ddd6c615f58914849508f6d2bedc14
2.0   fa297096a0ca09110b7d21c89a8987ed5e8bfbd377809221dd45f0da11319e30
```

## Windows packaging

```powershell
uv run --extra cohere --extra meetings --extra dev python scripts/build.py
```

Run `dist/Nova/Nova.exe`. Keep `_internal`, `models` and `config.yaml` together.
PyTorch makes this build larger than the former Parakeet-only executable, so it
uses a directory rather than extracting all dependencies from a single EXE each
time. All installed models are copied (HF download caches excluded). The build
checks the selected model instead of silently packaging a fallback-only setup.

The initial dictation-only Windows release was built with PyInstaller 6.22.3 and hooks
2026.11 (required here for Python 3.14's embedded Tcl/Tk 9 resources). It occupied
6.30 GiB with all three downloaded models: 5.48 GiB of models, 0.74 GiB in
`_internal`, and an 82 MiB executable. The full Transcribe 2.0 checkpoint accounts
for approximately 4 GiB of that model storage; Nano remains the configured engine.
The separate Parakeet-only debug package occupies 0.72 GiB.

These are historical sizes before the meeting feature and cleanup; see the
[audit report](audit-2026-12-08.md) for the cleaned package measurements.

`nova.log` is rotated and records startup failures. If the installation folder
is not writable, logging falls back to Nova's local data folder. The windowed executable also
displays startup errors in a Windows dialog. Notes and launcher settings are
stored next to the executable and preserved on rebuild. Dictation itself is
local; the optional App Launcher retains its existing, separately configured LLM
connection for text commands beginning with “nova”.

To check the packaged engine without opening the microphone, run
`dist/Nova/Nova.exe --check-audio sample-16khz-mono-pcm16.wav`. It transcribes the
file, writes the result and active backend to `dist/Nova/nova.log`, then exits.
This diagnostic returns a nonzero exit code on failure without opening an error
dialog, so it can also be used from scripts.

### Validation scope

- 149 automated tests passed with the locked environment, including real Parakeet
  inference, routing, cancellation, serialized decoding, model errors and build
  assembly that preserves user data.
- The release executable transcribed the French WAV with Nano (fallback disabled)
  and Parakeet, exercised the missing-model fallback and returned exit code 1
  with the download instruction when fallback was disabled. These checks used
  offline Hub settings and an unreachable HTTP proxy.
- The release GUI reached `Nova ready (cohere)` and closed cleanly. A source-level
  Tk smoke check exercised the visible overlay, note routing/storage/window and
  the unconfigured App Launcher settings window with isolated temporary data.
- A real microphone-to-editor push-to-talk session remains a manual check on the
  user's desktop. The automated latency test uses paced WAV input and a recording
  injection sink. The separate native typing check could not acquire foreground
  focus, so it deliberately sent no keystrokes. CUDA has not been tested on this
  Intel-only machine.

## Sources

- [Nano model card](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano)
- [2B model card](https://huggingface.co/CohereLabs/cohere-transcribe-2.0)
- [Transformers Cohere ASR v2](https://huggingface.co/docs/transformers/main/en/model_doc/cohere_asr_v2)
- Source revision and checkpoint revisions are pinned in `pyproject.toml` and
  `src/wisper/model_assets.py` respectively; both checkpoints use Apache 2.0.
