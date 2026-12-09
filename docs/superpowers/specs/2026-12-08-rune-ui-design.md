# Nova UI in Rune: design

## Intent

Everything the user sees in Nova is rebuilt with [Rune](https://github.com/anomalyco/rune), a GPU-rendered
Rust UI framework, so the app looks finished and moves smoothly. Everything else stays in Python: hotkey,
microphone, models, text injection, notes and launcher data, the LLM call. The two talk over a pipe.

Visible surfaces in scope: the dictation pill, the tray icon and its menu, the Notes window, the Applications
window (today "App Launcher"). The frozen-build startup error stays a native Windows message box.

## Decisions taken with the user

- **Pill:** keep today's place and shape (bottom centre, capsule). Look **B, "smoked transparent glass"**: dark
  translucent tint, no blur, a light rim and a top sheen; the desktop behind stays sharp. Option C/D (frosted,
  real blur) is deferred: Windows draws Acrylic only for a focused window, and the pill must never take focus.
- **Windows:** two separate windows, Notes and Applications, each opened from the tray as today.
- **Window look:** dark smoked glass matching the pill, with real Acrylic behind (these windows take focus,
  so Windows draws it). Proportions as in the approved mockup `windows-final` (titles in the title bar,
  compact rows, the assistant settings folded into one summary line).
- **Taste rules** (taste-skill, the parts that apply to a desktop app): palette and type dealt by its script,
  never violet; real application icons; one button style, one card style, one radius scale; buttons named
  "verb + object"; visible hover and press states.
- User approved the three proposals: note actions appear on hover; "Ajouter une application" opens the .exe
  picker and fills the name; no search bar in Notes.

## Spike results (this PC, Rune dev `554c6fd`, RTX 5070 Ti, Windows 11)

A throwaway crate exercised the riskiest paths before any design work:

| Check | Result |
|---|---|
| Pill window style | `WS_EX_NOACTIVATE`, `TRANSPARENT`, `LAYERED`, `TOPMOST` |
| Focus during show, text update, hide | unchanged (a focused red window behind kept the foreground) |
| Pill transparency | corners show the window behind at full colour; the body blends (red behind → 174,28,35) |
| Window Acrylic | works when the window is created with `transparent: true` |
| `AppHandle::show()` | shows without focusing: windows opened from the tray must also call `focus()` |
| Lifetime | closing the UI's stdin ends it; a killed UI is seen by the parent at once |
| Cost of the UI process | 87 MB RSS idle and hidden, 104 MB with the pill shown, 110 MB with a window; CPU 0 % idle, 0.5 % shown |
| Pipe encoding | non-UTF-8 input ended the spike: both sides must use UTF-8, and a bad line must be skipped |

Consequence to state plainly: the Rune process costs about 90 to 110 MB, so Nova's total memory does not go
down; the gain is the look and smoothness. The engine (760 MB to 2.2 GB) still dominates.

## Approaches

1. **Python stays the main process and starts `nova-ui.exe`; JSON lines over stdin/stdout.** Chosen. The
   current `app.py` wiring, `--check-audio`, the frozen multiprocessing engine and the Windows startup entry
   stay as they are. A pipe ties the two lifetimes together with no extra code.
2. Rune exe as the main process, Python started behind it. Rejected: the PyInstaller exe, its startup entry,
   error dialogs and `freeze_support` would all move for no user-visible gain.
3. A local HTTP or WebSocket API. Rejected: a port, auth and firewall prompts to solve what a pipe solves.

## Architecture

```
Nova.exe (Python)                         nova-ui.exe (Rust, Rune)
  hotkey, audio, engine process            pill overlay (non-activating)
  orchestrator, notes data, launcher       tray icon + native menu
  ui_bridge.RuneUI ── stdin  JSON ──▶       Notes window, Applications window
                   ◀── stdout JSON ──       stderr → nova-ui.log
```

- One switch for the whole UI: **Rune or tkinter, never mixed.** Rune is used when `nova-ui.exe` is found
  (next to `Nova.exe` when frozen, `ui/target/release/` in dev) and `NOVA_UI` is not `tk`. Otherwise the
  current tkinter UI runs unchanged. The fallback keeps dev machines without Rust, and CI, working; removing it
  is a later task.
- Python owns all data and its files (`notes.json`, `launcher.json`, `config.yaml`, the startup registry
  entry). The UI is a view: it receives full lists and sends intents back. Copying a note is done in the UI.
- If the UI process exits unexpectedly, Nova logs it and shuts down cleanly (without a tray there is no way to
  quit). If Python dies, the UI sees stdin close and exits.
- Python waits up to 15 s for the UI's `ready`. If it never comes (the exe fails to start, no GPU surface),
  Nova logs why and starts the tkinter UI instead, so dictation is never lost to a UI failure.
- Closing a window with its ✕ hides it; only "Quitter" in the tray ends Nova.

## Protocol

UTF-8 JSON, one object per line, flushed after every line in both directions. Python skips stdout lines that
are not JSON (Rune or a dependency may print). The UI skips input lines it cannot parse. Dictated text is never
logged above DEBUG on either side.

Python → UI (`"t"`):

| Message | Fields |
|---|---|
| `pill.show` / `pill.hide` | |
| `pill.text` | `text` |
| `pill.flash` | `text`, `ms` |
| `tray` | `listening`, `paused`, `busy` (`null`, `pausing`, `resuming`, `loading`), `model`, `models` (`key`, `label`, `available`), `startup` (`true`, `false`, or `null` when unavailable) |
| `notes` | `items` (`id`, `text`, `created_at`, `edited_at`?), `open` |
| `apps` | `items` (`name`, `path`, `exe`?), `llm` (`base_url`, `model`, `has_key`), `open`, `status`? (`text`, `ok`) |
| `quit` | |

UI → Python (`"e"`):

| Event | Fields |
|---|---|
| `ready` | |
| `tray` | `id`: `listening`, `model:<key>`, `notes`, `apps`, `pause`, `startup`, `quit` |
| `note.edit` / `note.delete` | `id`, `text` (edit only) |
| `app.add` | `name`, `path`, `exe` |
| `app.remove` | `name` |
| `llm.save` | `base_url`, `model`, `api_key` (only when the user typed a new one) |

The API key never travels to the UI; it gets `has_key` only.

## The UI crate (`ui/`)

- Rust 1.99.1 (`ui/rust-toolchain.toml`), Rune pinned to dev `554c6fd612efe7aaf74118b2cc256e5b63cd0b98`, with
  Rune's `[patch.crates-io]` block pinned to the same rev. Features: `native-file-dialog`, `tooling` (headless
  `--snap` for review). `Cargo.lock` committed, `ui/target/` ignored.
- Fonts embedded through `AppSpec::fonts`: Reddit Sans (400, 500, 600) and JetBrains Mono (400), SIL OFL, with
  their licence files in `ui/fonts/`.
- One stdin thread parses messages and drives the handles: `OverlayHandle::update/show/hide`,
  `AppHandle::update/show/focus`, `Tray::set_menu`. Writes to stdout go through one locked writer.
- **Pill:** `OverlaySpec` 330×54 pt, bottom edge, centred, non-interactive. Capsule radius 27, fill
  `rgba(12,14,22,.42)`, 1 px rim `rgba(255,255,255,.30)` plus a top sheen, five white bars animating on a 1 s
  cycle while shown, text 14/500 white revealed character by character (as today), truncated at the right.
  Flash messages use the same pill and hide after `ms`.
- **Tray:** native Windows menu (it cannot take the glass look; the user is told). Items: listening toggle,
  "Modèle" submenu (radio checks, uninstalled ones disabled with "(non installé)"), Notes, Applications,
  pause/resume with its busy label, "Démarrer avec Windows" (check), Quitter.
- **Windows:** created hidden with `transparent: true`, `WindowBackdrop::Acrylic`, `keep_running`; opening
  calls `show()` then `focus()`. Tokens from the mockup: ground `rgba(13,17,20,.74)`, surface
  `rgba(255,255,255,.055)` (hover `.09`), hairline `rgba(255,255,255,.09)`, ink `#e9eeec`, muted `#8fa09c`,
  action `#0e7c86`, focus ring `#5cc9c0`, danger `#ff8a80`; radii 12 (window), 10 (cards and rows), 8
  (controls); text 16/600 titles, 14.5 body, 12 meta, mono 11.5 to 12.5; buttons 30 high, 13.5/500.
  - Notes, 340 pt wide: title "Notes" and count in the title bar; cards with date, text, and on hover copy,
    edit (inline multi-line editor, Enregistrer / Annuler) and delete; footer hint "Dis « nova note » puis ton
    texte."; an empty state with the same hint.
  - Applications, 400 pt wide: rows 44 pt with the app's real icon (extracted from the .exe), name and path in
    mono, remove on hover; "Ajouter une application" opens the .exe picker, then an inline row with the name
    prefilled from the file's description (fallback: file name) to confirm; an "Assistant de commandes"
    summary (model, host) that unfolds into Serveur / Clé API / Modèle fields with Annuler and "Enregistrer
    les réglages"; status lines from Python under it.
- Visible text is French. The pill messages Python sends are translated to match.

## Python side

- `src/wisper/ui_bridge.py`: starts the UI, sends messages, reads events on a thread and dispatches them,
  routes the UI's stderr to `nova-ui.log`, and reports the UI's exit. It exposes the pill with the
  `OverlayHUD` methods the orchestrator already calls (`show`, `hide`, `update`, `flash`).
- `app.py` builds either the Rune or the tkinter UI and owns the tray state it pushes.
- `NoteManager` and `AppLauncher` keep their data code; with Rune they publish lists instead of building tk
  windows, and handle the UI's intents with their existing save, edit, delete, add and remove code.
- `scripts/build.py` runs `cargo build --release` in `ui/` and copies `nova-ui.exe` beside `Nova.exe`. A missing
  Rust toolchain stops the build with a clear message (the user always gets the Rune UI from a build).

## Tests

- Python: the bridge against a small fake UI process (framing, accents, non-JSON lines, event dispatch, UI
  exit, stdin closed on stop); NoteManager and AppLauncher intents; the UI switch.
- Rust: message parsing unit tests; headless `--snap` PNGs of the pill and both windows, read against the
  mockups.
- On this PC: dictate into Notepad with the pill shown (focus never moves), the tray menu, notes edit and
  delete, adding an app, saving the assistant settings, pause and resume, quit, then the packaged build.

## Non-goals

Pill blur (C/D, possible later with Rune's experimental `windows-system-material`), a settings window,
removing the tkinter fallback, macOS and Linux, Rust in CI.

## Amendment, 2026-12-09: PR #8 and the original look

The user asked to integrate PR #8 (meetings, imports, a five-tab Settings window, faster dictation) and to
recreate in Rune the original look rather than look B:

- **Pill:** the original tkinter pill. Navy vertical gradient `#252538` → `#171728`, 1 px white rim at
  alpha 36/255, a top highlight line at alpha 56/255, radius 29, height 58, width from `overlay_width`
  (default 220); five 3 px bars in a blue gradient `#4A6EF5` → `#90B8FF`; text `#d0e4ff`; on show a drop
  widens into the pill in about 336 ms (smoothstep); long text keeps its last words with a leading "…".
  Look B stays in git history (commit `afc81cf`).
- **Windows:** PR #8's palette: ground `#1e1e2e`, panel `#313244`, text `#cdd6f4`, muted `#a6adc8`,
  selection `#365477`, primary action `#4A6EF5` (the pill's blue). Reddit Sans stays. One button style,
  one card style, as before.
- **Scope:** Notes, Applications, Paramètres (five tabs), Réunions (main window). Réunions' dialogs (record
  preflight with the consent box, segment edit, speaker naming, send confirmation, translation) may stay
  in tkinter; their gates are kept unchanged wherever they move: consent before recording, the exact text
  and destination shown before any API send, the API key never sent to the UI.
- **Mixing is allowed** while windows move over: in Rune mode the unported tkinter windows run on a
  withdrawn Tk root in its own thread. Each ported window leaves tkinter; every commit leaves every
  feature reachable.

## Left to the builder

Exact motion curves, the bar animation shape, icon extraction details (Win32 `SHGetFileInfoW` or
`ExtractIconExW` to RGBA), and the order of commits.
