def save_pending(self):
    if self.win and self.win.winfo_exists():
        self._save_summary()
