from __future__ import annotations

import logging
from tkinter import messagebox

from wisper.shared.files.write_json import write_json

logger = logging.getLogger(__name__)


def _save(self) -> bool:
    try:
        write_json(self._path, self._data)
        return True
    except OSError as exc:
        logger.exception("Could not save launcher data to %s", self._path)
        if self._publish:
            self._show("Modifications non enregistrées : " + str(exc), False)
        else:
            messagebox.showerror("App Launcher", "Modifications non enregistrées.\n" + str(exc), parent=self._win)
        return False
