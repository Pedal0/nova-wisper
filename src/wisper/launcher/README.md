# launcher — voice app launcher driven by an LLM

Voice app launcher: asks an LLM which apps to open or close, and manages the registered apps.

- `constants.py` — dark theme colours, the default LLM settings and the LLM request timeout.
- `_extract_commands.py` — pure helper (testable without UI or network): pulls `{app_name, action}` commands out of LLM output.
- `_call_llm.py` — pure helper (testable without UI or network): one OpenAI-compatible chat request, returns the parsed commands.
- `app_launcher/` — the `AppLauncher` class and its methods.
