# config

The Nova settings: the `Config` dataclass and reading or writing `config.yaml`.

- `config.py` — the `Config` dataclass and its validation.
- `load_config.py` — reads `config.yaml` into a `Config`, ignoring unknown keys and migrating old ones.
- `save_config.py` — merges a `Config` into `config.yaml` and writes it atomically.
- `save_settings.py` — rewrites only some top-level keys, keeping the user's comments and layout.
