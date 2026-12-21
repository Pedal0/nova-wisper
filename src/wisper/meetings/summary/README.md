# meetings/summary — structured meeting minutes from the API

Structured meeting minutes; only the reviewed text is sent to the configured API.

- `constants.py` — French labels, the required label keys and the long-dash pattern.
- `request/` — the chat-completions calls that return minutes JSON.
- `minutes/` — building, validating and following minutes.
- `render/` — minutes as plain text and HTML.
- `translation/` — translating finished minutes.
