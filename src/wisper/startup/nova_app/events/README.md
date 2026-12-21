# startup/nova_app/events — NovaApp handlers for hotkey, tray, UI, meetings

Methods of `NovaApp` called by the hotkey, the tray, the Rune UI and the meetings.

- `on_ui_event.py` — dispatches a Rune UI event to the tray, notes, launcher, settings or meetings.
- `guarded_press.py` — starts dictation unless paused, disabled, in a meeting, quitting or switching model.
- `guarded_release.py` — ends dictation and reports fallback or failure.
- `on_toggle.py` — turns listening on or off.
- `on_pause_toggle.py` — pauses or resumes Nova.
- `resources.py` — gives the model up to a meeting and takes it back.
- `apply_config.py` — replaces the config and its log level.
- `model_available.py` — tells whether a tray model's files are installed.
- `on_model.py` — switches the dictation model and saves it.
- `announce_ready.py` — shows "Nova prête" or the Parakeet fallback.
