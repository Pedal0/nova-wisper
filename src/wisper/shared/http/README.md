# shared/http — rules for APIs that receive a key

Rules for talking to an API that receives a key.

- `check_api_url.py` — Rejects API URLs that are not http(s), carry credentials or parameters, or use plain HTTP off this PC.
- `open_api.py` — Opens a request and refuses redirects so the key never reaches another host.
