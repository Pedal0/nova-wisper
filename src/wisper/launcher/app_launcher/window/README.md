# launcher/app_launcher/window — tkinter window used without Rune

The tkinter window used when no Rune UI is connected.

- `_open_window.py` — opens or raises the window, or publishes the state to Rune.
- `_build_window.py` — builds the toplevel with its header and status bar.
- `_build_llm_section.py` — the LLM configuration fields and their Save button.
- `_build_apps_section.py` — the scrollable app list and the add-app form.
- `_refresh_app_list.py` — redraws the registered app rows.
- `_remove_app.py` — removes an app and refreshes the list.
