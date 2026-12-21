# launcher/app_launcher/api — entry points called from outside

Entry points called from outside, plus the background command run.

- `handle.py` — thread-safe: routes a voice command through the LLM, or opens the settings when unconfigured.
- `open_window.py` — thread-safe: opens the settings popup.
- `public_state.py` — the state the Rune Applications window receives, never the API key itself.
- `add_app.py` — adds an app from the Rune window.
- `remove_app.py` — removes an app by name.
- `save_llm.py` — saves the LLM settings from the Paramètres window.
- `_show.py` — publishes a status message to the Rune UI.
- `_run.py` — background thread: calls the LLM, parses the result and executes the actions.
