from __future__ import annotations

import logging
from tkinter import messagebox

from wisper.shared.files.write_json import write_json

logger = logging.getLogger(__name__)


def _save(self) -> bool:
    try:
        write_json(self._path, self._notes)
        return True
    except OSError as exc:
        logger.exception("Could not save notes to %s", self._path)
        if self._notify:
            self._notify("Notes non enregistrées sur disque : " + str(exc))
            return False
        self._schedule(lambda error=str(exc): messagebox.showerror(
            "Nova Notes", "Notes non enregistrées sur disque. Copiez le texte avant de fermer.\n" + error,
            parent=self._win))
        return False
