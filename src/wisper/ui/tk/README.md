# ui/tk — the tkinter interface

The tkinter interface: tray icon, Tk host thread, shared widgets, dictation overlay and halo.

- `tray_app/` — the `TrayApp` system tray icon.
- `tk_host/` — the `TkHost` Tk root on its own thread.
- `windows_ui/` — shared native widgets for the settings and meeting windows.
- `overlay/` — the `OverlayHUD` dictation capsule and its frame helpers.
- `halo/` — the translucent Win32 glow behind the capsule.
