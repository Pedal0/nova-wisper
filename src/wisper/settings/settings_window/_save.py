from tkinter import messagebox

from wisper.settings.constants import SAVED


def _save(self):
    try:
        self._apply({key: variable.get() for key, variable in self.variables.items()}, self.api_key.get(), self.startup.get())
        self.original = self.get_config()
        self.status.set(SAVED)
    except (ValueError, TypeError, OSError, RuntimeError) as exc:
        messagebox.showerror("Paramètres", str(exc), parent=self.win)
