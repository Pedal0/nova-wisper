from __future__ import annotations

from dataclasses import replace

from wisper.settings.constants import CHOICES, LABELS
from wisper.shared.api_key.load_api_key import load_api_key
from wisper.shared.api_key.save_summary_settings import save_summary_settings


def _apply(self, values: dict, api_key: str | None, startup: bool | None) -> str:
    original = self.get_config()
    converted = {}
    for key, value in values.items():
        if key not in LABELS:
            continue
        kind = type(getattr(original, key))
        try:
            if (kind is bool) != isinstance(value, bool) or (key in CHOICES and value not in CHOICES[key]):
                raise ValueError
            converted[key] = kind(value)
        except (TypeError, ValueError):
            raise ValueError(f"{LABELS[key]} : valeur invalide « {value} ».") from None
    cfg = replace(original, **converted)
    import keyboard
    try:
        keyboard.key_to_scan_codes(cfg.hotkey)
    except ValueError:
        raise ValueError(f"{LABELS['hotkey']} : touche inconnue « {cfg.hotkey} ».") from None
    if api_key is None:
        try:
            api_key = load_api_key(original.summary_base_url)
        except ValueError:
            api_key = ""  # bound to another URL: dropped, as the tkinter window does
    key = api_key.strip()
    save_summary_settings(self.path, cfg, key)
    self.apply_config(cfg)
    if self.startup_cmd and startup is not None:
        from wisper.shared.windows_startup.set_startup import set_startup
        set_startup(self.startup_cmd if startup else None)
    return key
