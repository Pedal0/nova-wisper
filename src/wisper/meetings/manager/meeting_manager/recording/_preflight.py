from tkinter import ttk
import shutil
import threading
import time
import tkinter as tk

from wisper.meetings.capture.meeting_recorder.meeting_recorder import MeetingRecorder
from wisper.meetings.capture.devices import devices
from wisper.meetings.manager.constants import PREFLIGHT_NOTICE
from wisper.ui.tk.windows_ui.window import window


def _preflight(self):
    if self.busy:
        self._open()
        return
    if self.publish:
        if not self.probe:
            self._preflight_rune()
        return
    if self.preflight and self.preflight.winfo_exists():
        self.preflight.lift()
        return
    if self.probe:
        return
    cfg = self.get_config()
    win = self.preflight = window("Enregistrer une réunion", "760x600")
    self._attach(win)
    win.grab_set()
    form = ttk.Frame(win, padding=20)
    form.pack(fill="both", expand=True)
    form.columnconfigure(1, weight=1)
    title = tk.StringVar()
    micro, output = tk.StringVar(value=cfg.meeting_microphone), tk.StringVar(value=cfg.meeting_output)
    fields = []
    for row, (label, variable) in enumerate((("Titre", title), ("Microphone", micro), ("Son PC (sortie de Teams / Jabber)", output))):
        ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=(0, 16), pady=12)
        widget = ttk.Entry(form, textvariable=variable) if row == 0 else ttk.Combobox(form, textvariable=variable, state="readonly")
        widget.grid(row=row, column=1, sticky="ew", pady=12)
        fields.append(widget)
    status = tk.StringVar(value="Recherche des périphériques…")
    ttk.Label(form, textvariable=status, wraplength=650).grid(row=3, column=0, columnspan=2, sticky="w", pady=12)
    ttk.Label(form, text=PREFLIGHT_NOTICE, wraplength=660).grid(row=4, column=0, columnspan=2, sticky="w", pady=12)
    informed = tk.BooleanVar(value=False)
    ttk.Checkbutton(form, text="Les participants sont informés de l’enregistrement.", variable=informed).grid(row=5, column=0, columnspan=2, sticky="w", pady=12)
    live_minutes = tk.BooleanVar(value=bool(cfg.summary_base_url and cfg.summary_model))
    ttk.Checkbutton(form, text="Préparer le CR en continu (chaque envoi de texte à confirmer)",
                    variable=live_minutes).grid(row=6, column=0, columnspan=2, sticky="w", pady=8)
    def loaded(result):
        if not win.winfo_exists():
            return
        mics, outputs = result
        fields[1]["values"] = [""] + [d["name"] for d in mics]
        fields[2]["values"] = [""] + [d["name"] for d in outputs]
        self.directory().mkdir(parents=True, exist_ok=True)
        status.set(f"{shutil.disk_usage(self.directory()).free / 2**30:.1f} Go disponibles · " + str(self.directory()))
    self._background(devices, loaded)
    probe_cancel = threading.Event()
    def close():
        probe_cancel.set()
        win.destroy()
    win.protocol("WM_DELETE_WINDOW", close)
    def probe():
        if self.probe:
            return
        probe_cancel.clear()
        recorder = self.probe = MeetingRecorder(None, micro.get(), output.get())
        def update():
            if self.probe is not recorder or not win.winfo_exists():
                return
            status.set(f"Micro : {recorder.levels['microphone'] * 100:.1f} % · Son PC : {recorder.levels['system'] * 100:.1f} %")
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
        def done(value):
            if win.winfo_exists():
                status.set(status.get() + " · Test terminé")
        self._background(job, done)
    def start():
        if self.probe:
            status.set("Attendre la fin du test des niveaux avant de démarrer.")
            return
        if not informed.get():
            status.set("Informer les participants, puis cocher la case avant de démarrer.")
            return
        values = title.get(), micro.get(), output.get()
        close()
        self._start_recording(*values, live_minutes=live_minutes.get())
    ttk.Button(form, text="Tester les niveaux (5 s)", command=probe).grid(row=7, column=0, sticky="w", pady=16)
    ttk.Button(form, text="Démarrer l’enregistrement", command=start).grid(row=7, column=1, sticky="e", pady=16)
