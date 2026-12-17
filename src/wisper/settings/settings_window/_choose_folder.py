from tkinter import filedialog


def _choose_folder(self):
    path = filedialog.askdirectory(parent=self.win)
    if path:
        self.variables["meeting_directory"].set(path)
