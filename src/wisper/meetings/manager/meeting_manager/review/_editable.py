from tkinter import messagebox


def _editable(self):
    if self.busy and self.selected == self.active_folder:
        if self.publish:
            self._ask({"kind": "message", "title": "Traitement en cours", "text": "Attendre la fin ou annuler le traitement avant de corriger."})
        else:
            messagebox.showinfo("Traitement en cours", "Attendre la fin ou annuler le traitement avant de corriger.", parent=self._parent())
        return False
    return self.selected is not None
