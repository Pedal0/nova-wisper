def _parent(self):
    """The dialogs' parent: the tkinter window, else the hidden Tk root."""
    return self.win if not self.publish and self.win and self.win.winfo_exists() else self.tk_root
