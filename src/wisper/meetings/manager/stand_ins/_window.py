class _Window:
    """Whether the Rune window is shown; the clipboard owner is the hidden Tk root."""
    def __init__(self, root):
        self.root, self.shown = root, True

    def winfo_exists(self):
        return True

    def state(self):
        return "normal" if self.shown else "withdrawn"

    def withdraw(self):
        self.shown = False

    def deiconify(self):
        self.shown = True

    def lift(self):
        pass

    def winfo_id(self):
        return self.root.winfo_id()
