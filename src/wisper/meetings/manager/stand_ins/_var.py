class _Var:
    """tk.StringVar's get/set without a Tk display."""
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value
