import uuid


# Rune draws the dialogs as cards in the Réunions window; Python keeps every check and decision.
def _ask(self, dialog, on_answer=lambda answer: None):
    """Queues a dialog for the Rune window and shows it. `on_answer` returns True to keep the dialog open."""
    dialog = dict(dialog, id=uuid.uuid4().hex[:8])
    self._dialogs.append((dialog, on_answer))
    self._open()
    return dialog
