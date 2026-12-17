def _hide(self):
    if self._summary_dirty:
        self._save_summary()
    # Closing the window answers its dialogs as cancelled: an unseen API request is refused, never sent.
    for dialog, _ in list(self._dialogs):
        self._answer(dialog["id"], {"action": "cancel"})
    self.win.withdraw()
