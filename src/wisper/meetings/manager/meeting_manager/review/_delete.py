from tkinter import messagebox


def _delete(self):
    if not self._editable():
        return
    folder = self.selected
    question = ("Supprimer la réunion", "Supprimer cette réunion, ses pistes audio et son compte rendu ?")
    if self.publish:
        def answer(a):
            if a.get("ok") is True and not (self.busy and folder == self.active_folder):
                self._delete_now(folder)
            return False
        self._ask({"kind": "confirm", "title": question[0], "text": question[1], "ok": "Supprimer", "danger": True}, answer)
    elif messagebox.askyesno(*question, parent=self._parent()):
        self._delete_now(folder)
