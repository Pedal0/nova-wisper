def _attach(self, dialog):
    if self.publish:
        # No tk window to sit above: keep consent, approval and confirmations in front of the Rune window.
        dialog.attributes("-topmost", True)
        dialog.lift()
        dialog.focus_force()
    elif self.win and self.win.winfo_exists():
        dialog.transient(self.win)
