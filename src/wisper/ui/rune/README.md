# ui/rune — JSON-lines link to nova-ui.exe (Rune)

Talks to nova-ui.exe (Rune): UTF-8 JSON lines, Python -> UI on stdin, UI -> Python on stdout.

- `find_ui_exe.py` — locates nova-ui.exe, or returns None to use tkinter.
- `rune_ui/` — the `RuneUI` class running the UI process.
- `rune_pill.py` — the `RunePill` class: the dictation pill drawn by Rune, with the `OverlayHUD` methods Nova calls.
- `rune_tray/` — the `RuneTray` class: the tray menu drawn by Rune.
