import threading

import pytest

pytest.importorskip("winreg")  # the tray is Windows-only
from wisper.ui.tk.tray_app.tray_app import TrayApp


def test_model_menu_lists_marks_and_switches():
    chosen, done = [], threading.Event()

    def on_model(key):
        chosen.append(key)
        done.set()

    tray = TrayApp(
        on_toggle=lambda state: None, on_quit=lambda: None,
        models=[("parakeet", "Parakeet"), ("nano", "Cohere nano"), ("2.0", "Cohere 2.0")],
        current_model=lambda: "parakeet", model_available=lambda key: key != "2.0", on_model=on_model,
    )
    model = next(item for item in tray._icon.menu.items if item.text.startswith("Modèle"))
    items = list(model.submenu.items)
    assert [i.text for i in items] == ["Parakeet", "Cohere nano", "Cohere 2.0 (non installé)"]
    assert [i.checked for i in items] == [True, False, False]
    assert [i.enabled for i in items] == [True, True, False]  # missing models cannot be picked
    items[1](tray._icon)
    assert done.wait(2) and chosen == ["nano"]
