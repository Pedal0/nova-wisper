# startup/nova_app/lifecycle — NovaApp run and shutdown

Methods of `NovaApp` that run it and shut it down.

- `run.py` — builds everything, starts the background thread, runs the UI loop and shuts down.
- `_start_background.py` — starts the hotkey and tray and preloads the model.
- `on_quit.py` — saves pending edits and stops every part off the UI thread.
