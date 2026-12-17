def close(self):
    if self.win and self.win.winfo_exists():
        self.win.destroy()
