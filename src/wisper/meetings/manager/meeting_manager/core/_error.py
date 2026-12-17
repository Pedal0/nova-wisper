from tkinter import messagebox


def _error(self, exc):
    self.status.set(str(exc))
    if self.publish:
        self._ask({"kind": "message", "title": "Nova Réunions", "text": str(exc)})
        return
    messagebox.showerror("Nova Réunions", str(exc), parent=self._parent())
