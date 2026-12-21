class _Text:
    """The tk.Text calls on the summary. `rev` moves only when Nova replaces the text, never on the user's typing."""
    def __init__(self):
        self.text, self.rev, self.readonly, self.modified = "", 0, False, False

    def get(self, start="1.0", end="end-1c"):
        return self.text

    def delete(self, start, end=None):
        self.text = ""
        self.rev += 1

    def insert(self, index, text):
        self.text = self.text + text if index == "end" else text + self.text
        self.rev += 1

    def configure(self, state=None):
        if state is not None:
            self.readonly = state == "disabled"

    def edit_modified(self, flag=None):
        if flag is None:
            return self.modified
        self.modified = flag

    def edit_reset(self):
        pass

    def typed(self, text):
        self.text, self.modified = text, True
