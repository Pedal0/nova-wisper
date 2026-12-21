from pathlib import Path
from tkinter import filedialog
import threading

from wisper.meetings.store.read_meeting import read_meeting


def _import(self, path=None):
    if self.busy or self.probe or self._closing.is_set():
        return
    from wisper.meetings.importing.constants import FILE_TYPES
    from wisper.meetings.importing.import_meeting import import_meeting
    if path is None:
        if self.publish:
            return  # Rune opens the native file dialog itself and sends meeting.import with the path
        path = filedialog.askopenfilename(parent=self._parent(), title="Importer une transcription ou un enregistrement de réunion",
                                          filetypes=FILE_TYPES)
    if not path or self.busy or self.probe or self._closing.is_set():
        return
    self.save_pending()
    self.busy = self.importing = True
    self.active_folder = None
    cancel = self.job_cancel = threading.Event()
    self.import_button.configure(state="disabled")
    self.status.set("Import de la réunion… · Annuler le traitement pour interrompre")
    directory = self.directory()
    def job():
        return import_meeting(Path(path), directory, cancel,
                              lambda value: self.schedule(lambda: self.status.set(value)))
    def done(folder):
        self.importing = self.busy = False
        self.active_folder = self.selected = folder
        self._mtime = None
        self._refresh_list()
        self.list.selection_set(folder.name)
        self._refresh_selected()
        data = read_meeting(folder / "meeting.json")
        if data["state"] == "ready":
            self.book.select(1)
            self.summary_status.set("Transcription importée · cliquer Générer… pour préparer le CR (chaque envoi à confirmer).")
        elif not cancel.is_set():
            self._launch(folder)
        self.import_button.configure(state="disabled" if self.busy else "normal")
        self.on_change()
    def failed(exc):
        self.importing = self.busy = False
        self.import_button.configure(state="normal")
        self.status.set(str(exc))
        if not isinstance(exc, InterruptedError):
            self._error(exc)
        self.on_change()
    self._background(job, done, failed)
