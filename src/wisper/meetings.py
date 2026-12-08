"""Meeting lifecycle and Tk review windows. All Tk work stays on the UI thread."""
from __future__ import annotations

import multiprocessing as mp
import logging
from pathlib import Path
import shutil
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import uuid

from wisper.meeting_capture import MeetingRecorder, devices
from wisper.meeting_store import (VoiceProfiles, create_meeting, delete_meeting, edit_segment, local_audio, meetings,
                                 enrollment_vectors, read_meeting, recover_meeting, user_data_dir, write_json)
from wisper.meeting_models import EMBEDDING_MODEL
from wisper.meeting_summary import generate_minutes, minutes_html, minutes_text, request_parts, transcript_text
from wisper.windows_ui import text_area, window


class MeetingManager:
    def __init__(self, schedule, tk_root, root, get_config, resources, on_change=lambda: None):
        self.schedule, self.tk_root, self.root = schedule, tk_root, root
        self.get_config, self.resources, self.on_change = get_config, resources, on_change
        self.win = self.preflight = None
        self.recorder = self.probe = self.process = None
        self.active_folder = self.selected = None
        self.busy = False
        self.stopping = False
        self.cancel = threading.Event()
        self.job_cancel = None
        self.status = tk.StringVar(value="Prêt à enregistrer")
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

    def directory(self):
        configured = self.get_config().meeting_directory
        return Path(configured).expanduser() if configured else user_data_dir() / "meetings"

    @property
    def recording(self):
        return self.recorder is not None and self.recorder.active

    def _error(self, exc):
        self.status.set(str(exc))
        messagebox.showerror("Nova Réunions", str(exc), parent=self.win if self.win and self.win.winfo_exists() else self.tk_root)

    def _background(self, job, done=lambda value: None, failed=None, wait_on_close=True):
        def run():
            try:
                value = job()
                if not self._closing.is_set():
                    self.schedule(lambda: None if self._closing.is_set() else done(value))
            except Exception as exc:
                if not self._closing.is_set():
                    self.schedule(lambda error=exc: None if self._closing.is_set() else (failed or self._error)(error))
            finally:
                with self._jobs_lock:
                    self._jobs.discard(threading.current_thread())
        thread = threading.Thread(target=run, daemon=True)
        with self._jobs_lock:
            if self._closing.is_set():
                return
            if wait_on_close:
                self._jobs.add(thread)
            thread.start()

    def open_window(self):
        self.schedule(self._open)

    def toggle_recording(self):
        self.schedule(self._stop_recording if self.recording else self._preflight)

    def _open(self):
        if self.win and self.win.winfo_exists():
            self.win.deiconify()
            self.win.lift()
            self._refresh_list()
            return
        self.win = window("Nova — Réunions", "1100x720")
        self.win.protocol("WM_DELETE_WINDOW", self._hide)
        toolbar = ttk.Frame(self.win, padding=12)
        toolbar.pack(fill="x")
        self.record_button = ttk.Button(toolbar, text="Enregistrer une réunion", command=lambda: self._stop_recording() if self.recording else self._preflight())
        self.record_button.pack(side="left")
        ttk.Button(toolbar, text="Reprendre la transcription", command=self._resume).pack(side="left", padx=8)
        ttk.Button(toolbar, text="Annuler le traitement", command=self._cancel).pack(side="left")
        ttk.Button(toolbar, text="Supprimer la réunion", command=self._delete).pack(side="right")
        body = ttk.Panedwindow(self.win, orient="horizontal")
        body.pack(fill="both", expand=True, padx=12)
        left = ttk.Frame(body)
        right = ttk.Frame(body)
        body.add(left, weight=1)
        body.add(right, weight=4)
        self.list = ttk.Treeview(left, columns=("title", "state"), show="headings", selectmode="browse", height=18)
        self.list.heading("title", text="Réunion")
        self.list.heading("state", text="État")
        self.list.column("title", width=160)
        self.list.column("state", width=85)
        self.list.pack(fill="both", expand=True)
        self.list.bind("<<TreeviewSelect>>", self._select)
        self.book = ttk.Notebook(right)
        self.book.pack(fill="both", expand=True)
        transcript = ttk.Frame(self.book, padding=8)
        summary = ttk.Frame(self.book, padding=8)
        self.book.add(transcript, text="Transcription et intervenants")
        self.book.add(summary, text="Compte rendu")
        self.segments = ttk.Treeview(transcript, columns=("time", "speaker", "text"), show="headings", selectmode="browse")
        for key, label, width in (("time", "Temps / source", 115), ("speaker", "Intervenant", 140), ("text", "Texte", 450)):
            self.segments.heading(key, text=label)
            self.segments.column(key, width=width, stretch=key == "text")
        scrollbar = ttk.Scrollbar(transcript, orient="vertical", command=self.segments.yview)
        self.segments.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.segments.pack(fill="both", expand=True)
        self.segments.bind("<Double-1>", lambda event: self._edit())
        self.segments.bind("<Return>", lambda event: self._edit())
        actions = ttk.Frame(transcript)
        actions.pack(fill="x", pady=10)
        ttk.Button(actions, text="Écouter", command=self._listen).pack(side="left")
        ttk.Button(actions, text="Corriger / attribuer", command=self._edit).pack(side="left", padx=6)
        ttk.Button(actions, text="Nommer / mémoriser la voix", command=self._name_speaker).pack(side="left")
        buttons = ttk.Frame(summary)
        buttons.pack(fill="x", pady=(0, 10))
        ttk.Button(buttons, text="Générer…", command=self._generate).pack(side="left")
        ttk.Button(buttons, text="Enregistrer les corrections", command=self._save_summary).pack(side="left", padx=6)
        ttk.Button(buttons, text="Copier pour Outlook", command=self._copy).pack(side="left")
        ttk.Button(buttons, text="Exporter HTML…", command=self._export).pack(side="left", padx=6)
        self.summary = text_area(summary)
        self.summary.pack(fill="both", expand=True)
        self.summary.bind("<<Modified>>", self._summary_modified)
        footer = ttk.Frame(self.win, padding=12)
        footer.pack(fill="x")
        ttk.Label(footer, textvariable=self.status, wraplength=1020).pack(anchor="w")
        self.meters = {}
        for source, label in (("microphone", "Micro"), ("system", "Son PC")):
            ttk.Label(footer, text=label).pack(side="left", padx=(0, 8))
            meter = ttk.Progressbar(footer, maximum=100, length=140)
            meter.pack(side="left", padx=(0, 20))
            self.meters[source] = meter
        self._refresh_list()

    def _summary_modified(self, event=None):
        if self.summary.edit_modified() and self.selected:
            self._summary_dirty = True
            self.summary.edit_modified(False)

    def _hide(self):
        if self._summary_dirty:
            self._save_summary()
        self.win.withdraw()

    def _refresh_list(self):
        if not self.win or not self.win.winfo_exists():
            return
        states = {"recording": "Enregistrement", "processing": "Traitement", "ready": "Prête", "recorded": "À transcrire",
                  "interrupted": "Interrompue", "cancelled": "À reprendre", "error": "Erreur"}
        rows = [(folder, data["title"], data["state"]) for folder, data in meetings(self.directory())]
        if self.active_folder and self.active_folder.exists() and all(folder != self.active_folder for folder, _, _ in rows):
            data = read_meeting(self.active_folder / "meeting.json")
            rows.insert(0, (self.active_folder, data["title"], data["state"]))
        current_ids = {folder.name for folder, _, _ in rows}
        for iid in self.list.get_children():
            if iid not in current_ids:
                self.list.delete(iid)
        self._folders = {folder.name: folder for folder, _, _ in rows}
        for folder, title, state in rows:
            values = (title, states.get(state, state))
            if self.list.exists(folder.name):
                self.list.item(folder.name, values=values)
            else:
                self.list.insert("", "end", iid=folder.name, values=values)

    def _select(self, event=None):
        selected = self.list.selection()
        if not selected:
            return
        folder = self._folders[selected[0]]
        if self.selected != folder:
            if self._summary_dirty:
                self._save_summary()
            self.selected, self._mtime = folder, None
        self._refresh_selected()

    def _refresh_selected(self):
        if not self.selected or not self.win or not self.win.winfo_exists():
            return
        self.summary.configure(state="disabled" if self.busy and self.selected == self.active_folder else "normal")
        stamp = (self.selected / "meeting.json").stat().st_mtime_ns
        if stamp == self._mtime:
            return
        data = read_meeting(self.selected / "meeting.json")
        self._mtime = stamp
        selected = self.segments.selection()
        self.segments.delete(*self.segments.get_children())
        for segment in data["segments"]:
            when = time.strftime("%H:%M:%S", time.gmtime(segment["start"]))
            tag = "micro" if segment["source"] == "microphone" else "PC"
            text = segment["text"] or "…"
            if segment.get("overlap"):
                text = "[voix superposées] " + text
            if segment.get("duplicate_of"):
                text = "[écho probable] " + text
            self.segments.insert("", "end", iid=segment["id"], values=(when + " " + tag, data["speakers"][segment["speaker"]]["name"], text))
        if selected and self.segments.exists(selected[0]):
            self.segments.selection_set(selected[0])
        if not self._summary_dirty:
            self.summary.configure(state="normal")
            self.summary.delete("1.0", "end")
            self.summary.insert("1.0", data.get("summary_text", ""))
            self.summary.edit_reset()
            self.summary.edit_modified(False)
            self._summary_dirty = False
            self.summary.configure(state="disabled" if self.busy and self.selected == self.active_folder else "normal")
        if not self.busy:
            self.status.set(data.get("error") or " · ".join(data.get("warnings", [])) or
                            ("Compte rendu à actualiser après correction." if data.get("summary_stale") and data.get("summary_text") else data.get("progress", "Réunion enregistrée")))

    def _preflight(self):
        if self.busy:
            self._open()
            return
        if self.preflight and self.preflight.winfo_exists():
            self.preflight.lift()
            return
        if self.probe:
            return
        cfg = self.get_config()
        win = self.preflight = window("Enregistrer une réunion", "760x540")
        if self.win and self.win.winfo_exists():
            win.transient(self.win)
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
        ttk.Label(form, text="Le son de la sortie choisie et le micro seront enregistrés séparément. "
                  "Le bouton Muet de Teams ne coupe pas le micro de Nova. Avec des haut-parleurs, un écho peut être capturé.\n"
                  "Transcription locale après l’arrêt. Le casque réduit les doublons.", wraplength=660).grid(row=4, column=0, columnspan=2, sticky="w", pady=12)
        informed = tk.BooleanVar(value=False)
        ttk.Checkbutton(form, text="Les participants sont informés de l’enregistrement.", variable=informed).grid(row=5, column=0, columnspan=2, sticky="w", pady=12)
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
            self._start_recording(*values)
        ttk.Button(form, text="Tester les niveaux (5 s)", command=probe).grid(row=6, column=0, sticky="w", pady=16)
        ttk.Button(form, text="Démarrer l’enregistrement", command=start).grid(row=6, column=1, sticky="e", pady=16)

    def _start_recording(self, title, microphone, output):
        if self.busy or self._closing.is_set():
            return
        self.save_pending()
        self.busy = True
        self._open()
        self.status.set("Préparation de l’enregistrement…")
        def job():
            try:
                self.resources(True)
                folder = create_meeting(self.directory(), title)
                recorder = MeetingRecorder(folder, microphone, output)
                recorder.start()
                self.active_folder, self.recorder = folder, recorder
            except Exception:
                self.resources(False)
                raise
            return folder, recorder
        def done(result):
            self.active_folder, self.recorder = result
            self._refresh_list()
            self.list.selection_set(self.active_folder.name)
            self.on_change()
        def failed(exc):
            self.busy = False
            self.resources(False)
            self._refresh_list()
            self._error(exc)
        self._background(job, done, failed)

    def _stop_recording(self):
        if not self.recording or self.stopping:
            return
        self.stopping = True
        self.status.set("Finalisation des pistes…")
        def done(value):
            error = self.recorder.error
            self.recorder = None
            self.stopping = False
            self.on_change()
            self._refresh_list()
            if error:
                self.busy = False
                self.resources(False)
                self._error(error)
            else:
                self._launch(self.active_folder, acquired=True)
        def failed(exc):
            self.stopping = False
            self._error(exc)
        self._background(self.recorder.stop, done, failed)

    def _resume(self):
        if self.busy or self.probe or not self.selected:
            return
        self._launch(self.selected)

    def _launch(self, folder, acquired=False):
        from wisper.meeting_worker import run_meeting
        self.save_pending()
        self.busy = True
        self.active_folder = folder
        self.status.set("Préparation du traitement local…")
        context = mp.get_context("spawn")
        cancel = self.job_cancel = context.Event()
        config = self.get_config()
        def watch():
            process = None
            try:
                if not acquired:
                    self.resources(True)
                if self._closing.is_set():
                    return folder
                process = context.Process(target=run_meeting, args=(folder, self.root, config, cancel))
                process.start()
                self.process = process
                cancelled_at = None
                while process.is_alive():
                    process.join(.25)
                    if cancel.is_set():
                        cancelled_at = cancelled_at or time.monotonic()
                        if time.monotonic() - cancelled_at > 3:
                            process.terminate()
                            process.join()
                data = read_meeting(folder / "meeting.json")
                if cancel.is_set() or process.exitcode != 0 or data["state"] == "processing":
                    data["state"] = "cancelled" if cancel.is_set() else "error"
                    data["error"] = "Traitement interrompu. Les passages terminés sont conservés ; reprendre est possible."
                    write_json(folder / "meeting.json", data)
            finally:
                if process and process.pid:
                    if process.is_alive():
                        process.terminate()
                        process.join()
                    process.close()
                self.process = None
                self.resources(False)
            return folder
        def done(value):
            self.busy = False
            self._refresh_list()
            self._refresh_selected()
            self.on_change()
        def failed(exc):
            self.busy = False
            self.resources(False)
            self._error(exc)
        self._background(watch, done, failed)

    def _cancel(self):
        self.cancel.set()
        if self.job_cancel:
            self.job_cancel.set()
        self.status.set("Annulation demandée ; les fichiers enregistrés sont conservés.")

    def _tick(self):
        if self._closing.is_set():
            return
        if self.recording:
            elapsed = time.strftime("%H:%M:%S", time.gmtime(time.perf_counter() - self.recorder.started))
            if not self.stopping:
                self.status.set("Enregistrement en cours · " + elapsed +
                                f" · {self.recorder.free_bytes / 2**30:.1f} Go libres · Dictée suspendue")
            if self.recorder.check() and not self.stopping:
                self._stop_recording()
        elif self.busy and self.active_folder and self.process:
            try:
                self.status.set(read_meeting(self.active_folder / "meeting.json").get("progress", "Traitement…"))
            except (OSError, ValueError):
                pass
        if self.win and self.win.winfo_exists() and self.win.state() != "withdrawn":
            self.record_button.configure(text="Arrêter l’enregistrement" if self.recording else "Enregistrer une réunion")
            for source, meter in self.meters.items():
                meter["value"] = min(100, self.recorder.levels[source] * 500) if self.recording else 0
            self._refresh_list()
            try:
                self._refresh_selected()
            except (OSError, ValueError) as exc:
                self.status.set(str(exc))
        self.tk_root.after(500, self._tick)

    def _selected_segment(self):
        if not self.selected or not self.segments.selection():
            raise ValueError("Sélectionner un passage de la transcription.")
        data = read_meeting(self.selected / "meeting.json")
        segment = next(s for s in data["segments"] if s["id"] == self.segments.selection()[0])
        return data, segment

    def _editable(self):
        if self.busy and self.selected == self.active_folder:
            messagebox.showinfo("Traitement en cours", "Attendre la fin ou annuler le traitement avant de corriger.", parent=self.win)
            return False
        return self.selected is not None

    def _listen(self):
        try:
            data, segment = self._selected_segment()
            path = local_audio(self.selected, segment["file"])
            start, end = segment["audio_start"], segment["audio_end"]
            def play():
                import sounddevice as sd
                from wisper.meeting_worker import read_audio
                samples, rate = read_audio(path, start, end)
                sd.play(samples, rate, blocking=True)
            self._background(play)
        except (ValueError, OSError) as exc:
            self._error(exc)

    def _edit(self):
        if not self._editable():
            return
        try:
            data, segment = self._selected_segment()
        except ValueError as exc:
            self._error(exc)
            return
        folder = self.selected
        win = window("Corriger le passage", "740x500")
        win.transient(self.win)
        win.grab_set()
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        form = ttk.Frame(win, padding=16)
        form.pack(fill="both", expand=True)
        choices = {value["name"] + " — " + key: key for key, value in data["speakers"].items()}
        name = tk.StringVar(value=next(label for label, key in choices.items() if key == segment["speaker"]))
        ttk.Label(form, text="Attribuer à un intervenant existant (fusion) ou créer un nouvel intervenant (séparation)", wraplength=680).pack(anchor="w")
        select = ttk.Combobox(form, textvariable=name, values=list(choices), state="readonly")
        select.pack(fill="x", pady=10)
        def new():
            label = simpledialog.askstring("Nouvel intervenant", "Nom", parent=win)
            if label:
                key = "manual_" + uuid.uuid4().hex[:8]
                data["speakers"][key] = {"name": label.strip(), "embeddings": []}
                choices[label + " — " + key] = key
                select["values"] = list(choices)
                name.set(label + " — " + key)
        ttk.Button(form, text="Nouvel intervenant", command=new).pack(anchor="w")
        editor = text_area(form)
        editor.insert("1.0", segment["text"])
        editor.pack(fill="both", expand=True, pady=10)
        include = tk.BooleanVar(value=not segment.get("duplicate_of"))
        if segment.get("duplicate_of"):
            ttk.Checkbutton(form, text="Inclure ce passage dans le compte rendu (écho probable)", variable=include).pack(anchor="w")
        merge = tk.BooleanVar(value=False)
        ttk.Checkbutton(form, text="Réattribuer aussi tous les passages de cette voix (fusion)", variable=merge).pack(anchor="w")
        def save():
            if self.busy and folder == self.active_folder:
                return
            current = read_meeting(folder / "meeting.json")
            key = choices[name.get()]
            current["speakers"].setdefault(key, data["speakers"][key])
            if merge.get() and key != segment["speaker"]:
                for other in current["segments"]:
                    if other["speaker"] == segment["speaker"] and other["id"] != segment["id"]:
                        edit_segment(current, other["id"], other["text"], key)
            edit_segment(current, segment["id"], editor.get("1.0", "end-1c"), key)
            if segment.get("duplicate_of") and include.get():
                edited = next(s for s in current["segments"] if s["id"] == segment["id"])
                edited["include_duplicate"] = True
                edited.pop("duplicate_of", None)
            write_json(folder / "meeting.json", current)
            win.destroy()
            self._refresh_selected()
        ttk.Button(form, text="Enregistrer", command=save).pack(anchor="e")

    def _name_speaker(self):
        if not self._editable():
            return
        try:
            data, segment = self._selected_segment()
            speaker = data["speakers"][segment["speaker"]]
            name = simpledialog.askstring("Nommer l’intervenant", "Nom pour tous ses passages dans cette réunion", initialvalue=speaker["name"], parent=self.win)
            if not name or not name.strip():
                return
            speaker["name"] = name.strip()
            vectors = enrollment_vectors(data, segment["speaker"])
            if vectors and messagebox.askyesno("Mémoriser la voix", "Reconnaître cette voix lors des prochaines réunions sur ce PC ?", parent=self.win):
                # A corrected identification must never poison the previously matched profile.
                previous = VoiceProfiles().load().get(speaker.get("profile_id"), {})
                key = speaker.get("profile_id") if previous.get("name") == name.strip() else None
                speaker["profile_id"] = VoiceProfiles().remember(name, vectors, EMBEDDING_MODEL, key)
            data["summary_stale"] = True
            write_json(self.selected / "meeting.json", data)
            self._refresh_selected()
        except (ValueError, OSError) as exc:
            self._error(exc)

    def _generate(self):
        if self.busy or self.probe or not self.selected:
            return
        self.save_pending()
        data = read_meeting(self.selected / "meeting.json")
        config = self.get_config()
        if data["state"] != "ready":
            self._error("Terminer la transcription avant de générer le compte rendu.")
            return
        if not config.summary_base_url or not config.summary_model:
            self._error("Renseigner URL et modèle dans Paramètres > Compte rendu.")
            return
        from wisper.secrets import load_api_key
        try:
            key = load_api_key(config.summary_base_url)
        except (OSError, ValueError) as exc:
            self._error(exc)
            return
        folder = self.selected
        win = window("Générer le compte rendu", "850x600")
        win.transient(self.win)
        win.grab_set()
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        parts = len(request_parts(transcript_text(data)))
        ttk.Label(frame, text=f"Destination : {config.summary_base_url}\nModèle : {config.summary_model}\n"
                  f"Le texte ci-dessous et les noms seront envoyés pour {parts} section(s), puis leur synthèse si nécessaire. "
                  "L’audio et les empreintes vocales restent locaux.", wraplength=790).pack(anchor="w", pady=(0, 12))
        preview = text_area(frame)
        preview.insert("1.0", transcript_text(data))
        preview.configure(state="disabled")
        preview.pack(fill="both", expand=True)
        def send():
            if self.busy or self._closing.is_set():
                return
            if data.get("summary_text") and not messagebox.askyesno("Régénérer", "Remplacer le compte rendu et ses corrections par une nouvelle synthèse ?", parent=win):
                return
            win.destroy()
            self.busy, self.active_folder = True, folder
            self._refresh_selected()
            self.cancel.clear()
            def job():
                first = True
                def approve(payload):
                    nonlocal first
                    if first:
                        first = False
                        return True  # The initial preview authorized this first request.
                    completed = threading.Event()
                    accepted = [False]
                    def prompt():
                        if self._closing.is_set() or self.cancel.is_set():
                            completed.set()
                            return
                        dialog = window("Confirmer la requête suivante", "850x600")
                        dialog.transient(self.win)
                        dialog.grab_set()
                        ttk.Label(dialog, text="Destination : " + config.summary_base_url + "\nRelire la section ou la synthèse à envoyer.", wraplength=780).pack(padx=16, pady=16)
                        preview = text_area(dialog)
                        preview.insert("1.0", payload)
                        preview.configure(state="disabled")
                        preview.pack(fill="both", expand=True, padx=16)
                        def finish(confirmed=False):
                            accepted[0] = confirmed
                            completed.set()
                            dialog.destroy()
                        dialog.protocol("WM_DELETE_WINDOW", finish)
                        ttk.Button(dialog, text="Envoyer cette requête", command=lambda: finish(True)).pack(pady=16)
                    self.schedule(prompt)
                    while not completed.wait(.1):
                        if self.cancel.is_set() or self._closing.is_set():
                            return False
                    return accepted[0]
                return generate_minutes(data, config, key, self.cancel,
                                        lambda value: self.schedule(lambda: self.status.set(value)), approve)
            def done(result):
                self.busy = False
                if self.cancel.is_set():
                    self.status.set("Génération annulée")
                    self._refresh_selected()
                    return
                current = read_meeting(folder / "meeting.json")
                current["minutes"] = result
                current["summary_text"] = minutes_text(current, result)
                current["summary_stale"] = False
                write_json(folder / "meeting.json", current)
                self._refresh_selected()
                if self.selected == folder:
                    self.book.select(1)
                self.status.set("Compte rendu prêt à relire et à copier dans Outlook.")
            def failed(exc):
                self.busy = False
                self._error(exc)
            self._background(job, done, failed, wait_on_close=False)
        ttk.Button(frame, text="Envoyer le texte et générer", command=send).pack(anchor="e", pady=(12, 0))

    def _save_summary(self):
        if not self.selected or not self._summary_dirty:
            return
        if self.busy and self.selected == self.active_folder:
            return
        data = read_meeting(self.selected / "meeting.json")
        data["summary_text"] = self.summary.get("1.0", "end-1c")
        write_json(self.selected / "meeting.json", data)
        self._summary_dirty = False

    def save_pending(self):
        if self.win and self.win.winfo_exists():
            self._save_summary()

    def _copy(self):
        from wisper.html_clipboard import copy_html
        text = self.summary.get("1.0", "end-1c").strip()
        if text:
            try:
                self._save_summary()
                copy_html(minutes_html(text), text, self.win.winfo_id())
                self.status.set("Mail copié avec sa mise en forme. Coller dans un nouveau message Outlook.")
            except (RuntimeError, OSError) as exc:
                self._error(exc)

    def _export(self):
        text = self.summary.get("1.0", "end-1c").strip()
        if text:
            path = filedialog.asksaveasfilename(parent=self.win, defaultextension=".html", filetypes=[("Mail HTML", "*.html")])
            if path:
                try:
                    self._save_summary()
                    Path(path).write_text('<!doctype html><html><head><meta charset="utf-8"></head><body>' + minutes_html(text) + "</body></html>", encoding="utf-8")
                except OSError as exc:
                    self._error(exc)

    def _delete(self):
        if not self._editable():
            return
        if messagebox.askyesno("Supprimer la réunion", "Supprimer cette réunion, ses pistes audio et son compte rendu ?", parent=self.win):
            try:
                delete_meeting(self.selected)
            except OSError as exc:
                self._error(exc)
                return
            if self.active_folder == self.selected:
                self.active_folder = None
            self.selected = None
            self._summary_dirty = False
            self.segments.delete(*self.segments.get_children())
            self.summary.delete("1.0", "end")
            self.summary.edit_modified(False)
            self._refresh_list()

    def close(self):
        """Called from the shutdown worker, before destroying the Tk event loop."""
        self._closing.set()
        self.cancel.set()
        if self.job_cancel:
            self.job_cancel.set()
        with self._jobs_lock:
            jobs = list(self._jobs)
        for job in jobs:
            job.join()
        if self.probe:
            self.probe.stop()
        if self.recorder:
            self.recorder.stop()
        self.resources(False)
