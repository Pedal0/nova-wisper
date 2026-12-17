from __future__ import annotations

import pystray


def _model_item(self, key, label, current_model, model_available) -> pystray.MenuItem:
    return pystray.MenuItem(
        lambda item: label if model_available(key) else f"{label} (non installé)",
        lambda: self._choose_model(key),
        checked=lambda item: current_model() == key,
        enabled=lambda item: not self._model_busy and model_available(key),
        radio=True,
    )
