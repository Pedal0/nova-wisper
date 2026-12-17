import logging
import threading
import tkinter as tk

from wisper.meetings.manager.stand_ins._var import _Var
from wisper.meetings.store.meetings import meetings
from wisper.meetings.store.recover_meeting import recover_meeting


def __init__(self, schedule, tk_root, root, get_config, resources, on_change=lambda: None, publish=None):
    self.schedule, self.tk_root, self.root = schedule, tk_root, root
    self.get_config, self.resources, self.on_change = get_config, resources, on_change
    # Set when Rune draws the main window: the widgets below become stand-ins and their state is published.
    self.publish, self._published, self._sent = publish, None, (None, None)
    self._dialogs, self._import_types = [], []
    self.win = self.preflight = None
    self.recorder = self.probe = self.process = None
    self.active_folder = self.selected = None
    self.busy = False
    self.stopping = False
    self.transcribing = False
    self.importing = False
    self.summary_folder = None
    self.cancel = threading.Event()
    self.job_cancel = None
    variable = _Var if publish else tk.StringVar
    self.status = variable(value="Prêt à enregistrer")
    self.summary_status = variable(value="")
    self._summary_dirty = False
    self._mtime = None
    self._closing = threading.Event()
    self._jobs = set()
    self._jobs_lock = threading.Lock()
    for folder, data in meetings(self.directory()):
        if data["state"] in ("recording", "stopping", "processing"):
            try:
                recover_meeting(folder)
            except (OSError, ValueError, KeyError, TypeError):
                logging.getLogger(__name__).exception("Could not recover meeting %s", folder)
    self.tk_root.after(500, self._tick)
