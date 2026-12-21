# shared/free_models — OpenRouter free-model fallback

OpenRouter free-model fallback.

Free OpenRouter models come and go: a model loses its last provider (HTTP 404) or
its shared pool is busy (429, 502, 503). When the configured model is itself a
free one, another free model from OpenRouter's public catalog takes over, and the
one that worked is tried first next time. A paid model is never swapped for a
free one: free providers may keep what they receive.

- `_api_root.py` — Strips `/chat/completions` from an API base URL.
- `_is_free.py` — Tells whether a catalog entry costs nothing.
- `_status.py` — Reads the HTTP status of an exception.
- `applies.py` — Tells whether the fallback applies to this URL and model.
- `call_with_fallback.py` — Runs a call and retries it with other free models when one is unavailable.
- `constants.py` — Fallback statuses, retry limit, catalog cache time and minimum completion size.
- `free_models.py` — Lists free text models able to answer at length, cached for 10 minutes.
- `reset.py` — Clears the cached catalog and remembered working models.
- `state.py` — The lock, the catalog cache and the working-model map, mutated in place.
