# ui/tk/tray_app — tkinter system tray icon

System tray icon: toggles listening, opens notes, quits the app.

- `_make_icon.py` — draws the tray icon, red while recording.
- `tray_app.py` — the `TrayApp` class, assembling its methods.
- `init.py` — constructor building the menu and the icon.
- `_toggle.py` — toggles listening.
- `_toggle_pause.py` — pauses or resumes the model on a thread.
- `_model_item.py` — one entry of the model menu.
- `_choose_model.py` — switches the model on a thread.
- `_toggle_startup.py` — toggles the Windows startup entry.
- `_quit.py` — quits the app.
- `stop.py` — stops the icon.
- `run_detached.py` — shows the icon without blocking.
- `refresh.py` — redraws the icon and the title while recording.
