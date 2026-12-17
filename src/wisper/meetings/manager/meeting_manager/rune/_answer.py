def _answer(self, dialog_id, answer):
    for index, (dialog, on_answer) in enumerate(self._dialogs):
        if dialog["id"] == dialog_id:
            if not on_answer(answer):
                self._dismiss(dialog_id)
            return
