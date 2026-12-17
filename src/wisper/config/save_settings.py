from __future__ import annotations

from pathlib import Path
import os
import re


def save_settings(path: str | Path, **values: str) -> None:
    """Rewrite only these top-level keys, keeping the user's comments and layout."""
    path = Path(path)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    for key, value in values.items():
        line = f'{key}: "{value}"'
        text, found = re.subn(rf'^{key}:[^\S\n]*("[^"\n]*"|\'[^\'\n]*\'|[^\s#]*)', lambda _: line, text, count=1, flags=re.M)
        if not found:
            text += ("\n" if text and not text.endswith("\n") else "") + line + "\n"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)  # atomic: a crash never leaves a half-written config
