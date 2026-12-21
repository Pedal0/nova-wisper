import time

from wisper.meetings.store.read_meeting import read_meeting


def _tick(self):
    if self._closing.is_set():
        return
    if self.recording:
        elapsed = time.strftime("%H:%M:%S", time.gmtime(time.perf_counter() - self.recorder.started))
        if not self.stopping:
            self.status.set("Enregistrement en cours · " + elapsed +
                            f" · {self.recorder.free_bytes / 2**30:.1f} Go libres · Dictée suspendue")
            try:
                data = read_meeting(self.active_folder / "meeting.json")
                processed = time.strftime("%H:%M:%S", time.gmtime(data.get("processed_until", 0)))
                detail = data.get("error") or data.get("progress", "Préparation du premier lot")
                self.status.set(self.status.get() + f"\nTraité jusqu’à {processed} · {detail}")
            except (OSError, ValueError):
                pass
        if self.recorder.check() and not self.stopping:
            self._stop_recording()
    elif self.busy and self.active_folder and self.process:
        try:
            self.status.set(read_meeting(self.active_folder / "meeting.json").get("progress", "Traitement…"))
        except (OSError, ValueError):
            pass
    if self.win and self.win.winfo_exists() and self.win.state() != "withdrawn":
        self.record_button.configure(text="Arrêter l’enregistrement" if self.recording else "Enregistrer une réunion")
        self.import_button.configure(state="disabled" if self.busy or self.probe else "normal")
        for source, meter in self.meters.items():
            meter["value"] = min(100, self.recorder.levels[source] * 500) if self.recording else 0
        self._refresh_list()
        try:
            self._refresh_selected()
        except (OSError, ValueError) as exc:
            self.status.set(str(exc))
        self._publish()
    self.tk_root.after(500, self._tick)
