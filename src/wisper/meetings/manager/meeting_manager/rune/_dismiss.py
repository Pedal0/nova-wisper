def _dismiss(self, dialog_id):
    self._dialogs = [entry for entry in self._dialogs if entry[0]["id"] != dialog_id]
    self._publish()
