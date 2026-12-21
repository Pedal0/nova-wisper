import shutil
import threading
import time

from wisper.meetings.capture.meeting_recorder.meeting_recorder import MeetingRecorder
from wisper.meetings.capture.devices import devices
from wisper.meetings.manager.constants import PREFLIGHT_NOTICE


def _preflight_rune(self):
    """The consent dialog in Rune: the same devices, level test and gates as the tkinter one, checked here."""
    if any(dialog["kind"] == "preflight" for dialog, _ in self._dialogs):
        self._open()
        return
    cfg = self.get_config()
    probe_cancel = threading.Event()
    def set_status(text):
        dialog["status"] = text
        self._publish()
    def loaded(result):
        mics, outputs = result
        dialog["microphones"] = [""] + [d["name"] for d in mics]
        dialog["outputs"] = [""] + [d["name"] for d in outputs]
        self.directory().mkdir(parents=True, exist_ok=True)
        set_status(f"{shutil.disk_usage(self.directory()).free / 2**30:.1f} Go disponibles · " + str(self.directory()))
    def probe(microphone, output):
        probe_cancel.clear()
        recorder = self.probe = MeetingRecorder(None, microphone, output)
        def update():
            if self.probe is recorder:
                set_status(f"Micro : {recorder.levels['microphone'] * 100:.1f} % · Son PC : {recorder.levels['system'] * 100:.1f} %")
        def job():
            try:
                self.resources(True)
                if not probe_cancel.is_set() and not self._closing.is_set():
                    recorder.start()
                    until = time.monotonic() + 5
                    while not probe_cancel.wait(.15) and not self._closing.is_set() and time.monotonic() < until:
                        self.schedule(update)
            finally:
                recorder.stop()
                self.resources(False)
                self.probe = None
        self._background(job, lambda value: set_status(dialog["status"] + " · Test terminé"))
    def answer(a):
        action = a.get("action")
        if action == "probe":
            if not self.probe:
                probe(a.get("microphone", ""), a.get("output", ""))
            return True
        if action == "start":
            if self.probe:
                set_status("Attendre la fin du test des niveaux avant de démarrer.")
                return True
            if a.get("informed") is not True:
                set_status("Informer les participants, puis cocher la case avant de démarrer.")
                return True
            probe_cancel.set()
            self._start_recording(a.get("title", ""), a.get("microphone", ""), a.get("output", ""),
                                  live_minutes=a.get("live_minutes") is True)
            return False
        probe_cancel.set()
        return False
    dialog = self._ask({"kind": "preflight", "title": "Enregistrer une réunion",
                        "microphones": [cfg.meeting_microphone], "outputs": [cfg.meeting_output],
                        "microphone": cfg.meeting_microphone, "output": cfg.meeting_output,
                        "status": "Recherche des périphériques…", "text": PREFLIGHT_NOTICE,
                        "live_minutes": bool(cfg.summary_base_url and cfg.summary_model)}, answer)
    self._background(devices, loaded)
