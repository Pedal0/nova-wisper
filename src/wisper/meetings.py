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
                                 enrollment_vectors, read_json, read_meeting, recover_meeting)
from wisper.shared.files.user_data_dir import user_data_dir
from wisper.shared.files.write_json import write_json
from wisper.meeting_models import EMBEDDING_MODEL
from wisper.meeting_summary import follow_minutes, minutes_html, minutes_text, translate_minutes
from wisper.windows_ui import text_area, window


PREFLIGHT_NOTICE = ("Le son de la sortie choisie et le micro seront enregistrés séparément. "
                    "Le bouton Muet de Teams ne coupe pas le micro de Nova. Avec des haut-parleurs, un écho peut être capturé.\n"
                    "Transcription locale par lots de 10 secondes pendant l’enregistrement. Le casque réduit les doublons.")


class _Var:
    """tk.StringVar's get/set without a Tk display."""
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class _Tree:
    """The ttk.Treeview calls MeetingManager makes; rows in display order, for the Rune window."""
    def __init__(self):
        self.rows, self.selected, self.version = {}, (), 0

    def get_children(self):
        return tuple(self.rows)

    def exists(self, iid):
        return iid in self.rows

    def item(self, iid, option=None, values=None):
        if values is None:
            return self.rows[iid] if option == "values" else {"values": self.rows[iid]}
        self.rows[iid] = tuple(values)
        self.version += 1

    def insert(self, parent, index, iid, values):
        self.rows[iid] = tuple(values)
        self.move(iid, parent, index)
        self.version += 1
        return iid

    def move(self, iid, parent, index):
        order = [key for key in self.rows if key != iid]
        order.insert(len(order) if index == "end" else index, iid)
        if list(self.rows) != order:
            self.rows = {key: self.rows[key] for key in order}
            self.version += 1

    def delete(self, *iids):
        for iid in iids:
            self.rows.pop(iid, None)
        self.selected = tuple(iid for iid in self.selected if iid in self.rows)
        self.version += 1

    def selection(self):
        return self.selected

    def selection_set(self, iid):
        self.selected = (iid,) if iid in self.rows else ()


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


class _Book:
    def __init__(self):
        self.tab = 0

    def select(self, index):
        self.tab = index


class _Button:
    def __init__(self):
        self.options = {}

    def configure(self, **options):
        self.options.update(options)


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


class MeetingManager:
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

    def directory(self):
        configured = self.get_config().meeting_directory
        return Path(configured).expanduser() if configured else user_data_dir() / "meetings"

    @property
    def recording(self):
        return self.recorder is not None and self.recorder.active

    def _error(self, exc):
        self.status.set(str(exc))
        if self.publish:
            self._ask({"kind": "message", "title": "Nova Réunions", "text": str(exc)})
            return
        messagebox.showerror("Nova Réunions", str(exc), parent=self._parent())

    # Rune draws the dialogs as cards in the Réunions window; Python keeps every check and decision.
    def _ask(self, dialog, on_answer=lambda answer: None):
        """Queues a dialog for the Rune window and shows it. `on_answer` returns True to keep the dialog open."""
        dialog = dict(dialog, id=uuid.uuid4().hex[:8])
        self._dialogs.append((dialog, on_answer))
        self._open()
        return dialog

    def _answer(self, dialog_id, answer):
        for index, (dialog, on_answer) in enumerate(self._dialogs):
            if dialog["id"] == dialog_id:
                if not on_answer(answer):
                    self._dismiss(dialog_id)
                return

    def _dismiss(self, dialog_id):
        self._dialogs = [entry for entry in self._dialogs if entry[0]["id"] != dialog_id]
        self._publish()

    def _parent(self):
        """The dialogs' parent: the tkinter window, else the hidden Tk root."""
        return self.win if not self.publish and self.win and self.win.winfo_exists() else self.tk_root

    def _attach(self, dialog):
        if self.publish:
            # No tk window to sit above: keep consent, approval and confirmations in front of the Rune window.
            dialog.attributes("-topmost", True)
            dialog.lift()
            dialog.focus_force()
        elif self.win and self.win.winfo_exists():
            dialog.transient(self.win)

    def _publish(self, open_=False):
        """Sends the Rune window what changed; the transcript and the summary text only when they did."""
        if not self.publish or not self.win:
            return
        def first(tree):
            return tree.selected[0] if tree.selected else None
        state = {
            "recording": self.recording, "busy": self.busy, "probing": self.probe is not None,
            "status": self.status.get(), "summary_status": self.summary_status.get(),
            "levels": {source: meter.get("value", 0) for source, meter in self.meters.items()},
            "items": [{"id": iid, "title": values[0], "state": values[1]} for iid, values in self.list.rows.items()],
            "selected": first(self.list), "segment": first(self.segments), "tab": self.book.tab,
            "summary_rev": self.summary.rev, "readonly": self.summary.readonly,
            # A copy: dialogs change in place (the preflight's levels), and the change must show as one.
            "dialog": dict(self._dialogs[-1][0]) if self._dialogs else None,  # the newest on top, as a stack
            "import_types": self._import_types,
        }
        message = dict(state, open=open_)
        if open_ or self._sent[0] != self.segments.version:
            message["segments"] = [{"id": iid, "when": values[0], "speaker": values[1], "text": values[2]}
                                   for iid, values in self.segments.rows.items()]
        if open_ or self._sent[1] != self.summary.rev:
            message["summary"] = self.summary.text
        if not open_ and state == self._published and len(message) == len(state) + 1:
            return
        self._published, self._sent = state, (self.segments.version, self.summary.rev)
        self.publish(message)

    def handle(self, event):
        """A Rune window event, on the Tk thread. Buttons reach the same entry points, gates included, as tkinter's."""
        kind = event.get("e")
        if kind == "meeting.select" and self.list.exists(event.get("id")):
            self.list.selection_set(event["id"])
            self._select()
        elif kind == "meeting.segment":
            self.segments.selection_set(event.get("id"))
        elif kind == "meeting.tab":
            self.book.select(1 if event.get("index") == 1 else 0)
        elif kind == "meeting.summary":
            if self.selected and event.get("id") == self.selected.name and not self.summary.readonly:
                self.summary.typed(event.get("text", ""))
                self._summary_modified()
        elif kind == "meeting.dialog":
            self._answer(event.get("id"), event.get("answer") or {})
        elif kind == "meeting.import" and event.get("path"):
            self._import(event["path"])
        elif kind == "meeting.export" and event.get("path"):
            self._export(event["path"])
        elif kind == "meeting.action":
            actions = {"record": lambda: self._stop_recording() if self.recording else self._preflight(),
                       "import": self._import, "delete": self._delete, "resume": self._resume, "cancel": self._cancel,
                       "listen": self._listen, "edit": self._edit, "name": self._name_speaker, "generate": self._generate,
                       "save_summary": self._save_summary, "copy": self._copy, "export": self._export,
                       "translate": self._translate, "hide": self._hide}
            action = actions.get(event.get("id"))
            if action:
                action()
        self._publish()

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
        if self.publish:
            if not self.win:
                self.win = _Window(self.tk_root)
                self.list, self.segments, self.summary, self.book = _Tree(), _Tree(), _Text(), _Book()
                self.record_button, self.import_button = _Button(), _Button()
                self.meters = {"microphone": {}, "system": {}}
                from wisper.meeting_import import MEDIA_FORMATS, TEXT_FORMATS
                self._import_types = sorted(suffix.lstrip(".") for suffix in TEXT_FORMATS | MEDIA_FORMATS)
            self.win.deiconify()
            self._refresh_list()
            self._publish(open_=True)
            return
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
        self.import_button = ttk.Button(toolbar, text="Importer une réunion…", command=self._import)
        self.import_button.pack(side="left", padx=8)
        ttk.Button(toolbar, text="Supprimer la réunion", command=self._delete).pack(side="right")
        processing = ttk.Frame(self.win, padding=(12, 0, 12, 8))
        processing.pack(fill="x")
        ttk.Button(processing, text="Reprendre la transcription", command=self._resume).pack(side="left")
        ttk.Button(processing, text="Annuler le traitement", command=self._cancel).pack(side="left", padx=8)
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
        exports = ttk.Frame(summary)
        exports.pack(fill="x", pady=(0, 8))
        ttk.Button(exports, text="Copier pour Outlook", command=self._copy).pack(side="left")
        ttk.Button(exports, text="Exporter HTML…", command=self._export).pack(side="left", padx=6)
        ttk.Button(exports, text="Traduire le CR…", command=self._translate).pack(side="left")
        self.summary = text_area(summary)
        self.summary.pack(fill="both", expand=True)
        self.summary.bind("<<Modified>>", self._summary_modified)
        footer = ttk.Frame(self.win, padding=12)
        footer.pack(side="bottom", fill="x", before=body)
        ttk.Label(footer, textvariable=self.status, wraplength=1020).pack(anchor="w")
        ttk.Label(footer, textvariable=self.summary_status, wraplength=1020).pack(anchor="w")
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
        # Closing the window answers its dialogs as cancelled: an unseen API request is refused, never sent.
        for dialog, _ in list(self._dialogs):
            self._answer(dialog["id"], {"action": "cancel"})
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
        stamp = tuple(path.stat().st_mtime_ns if path.exists() else None for path in
                      (self.selected / name for name in ("meeting.json", "capture.json", "minutes-cache.json")))
        if stamp == self._mtime:
            return
        data = read_meeting(self.selected / "meeting.json")
        self._mtime = stamp
        selected = self.segments.selection()
        ids = {s["id"] for s in data["segments"]}
        for iid in self.segments.get_children():
            if iid not in ids:
                self.segments.delete(iid)
        for index, segment in enumerate(data["segments"]):
            when = "—" if segment.get("untimed") else time.strftime("%H:%M:%S", time.gmtime(segment["start"]))
            tag = {"microphone": "micro", "system": "PC", "transcript": "texte"}.get(segment["source"], segment["source"])
            text = segment["text"] or "…"
            if segment.get("overlap"):
                text = "[voix superposées] " + text
            if segment.get("duplicate_of"):
                text = "[écho probable] " + text
            values = (when + " " + tag, data["speakers"][segment["speaker"]]["name"], text)
            if self.segments.exists(segment["id"]):
                if tuple(self.segments.item(segment["id"], "values")) != values:
                    self.segments.item(segment["id"], values=values)
                self.segments.move(segment["id"], "", index)
            else:
                self.segments.insert("", index, iid=segment["id"], values=values)
        if selected and self.segments.exists(selected[0]):
            self.segments.selection_set(selected[0])
        if not self._summary_dirty:
            self.summary.configure(state="normal")
            self.summary.delete("1.0", "end")
            text = data.get("summary_text", "")
            cache_path = self.selected / "minutes-cache.json"
            if not text and cache_path.exists():
                text = read_json(cache_path).get("draft_text", "")
            self.summary.insert("1.0", text)
            self.summary.edit_reset()
            self.summary.edit_modified(False)
            self._summary_dirty = False
            self.summary.configure(state="disabled" if self.busy and self.selected == self.active_folder else "normal")
        if not self.busy:
            self.status.set(data.get("error") or " · ".join(data.get("warnings", [])) or
                            ("Compte rendu à actualiser après correction." if data.get("summary_stale") and data.get("summary_text") else data.get("progress", "Réunion enregistrée")))

    def _import(self, path=None):
        if self.busy or self.probe or self._closing.is_set():
            return
        from wisper.meeting_import import FILE_TYPES, import_meeting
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

    def _start_recording(self, title, microphone, output, live_minutes=False):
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
            self.selected, self._mtime = self.active_folder, None
            self._launch(self.active_folder, acquired=True, live=True)
            if live_minutes:
                self._generate()
            self.on_change()
        def failed(exc):
            self.busy = False
            self.resources(False)
            self._refresh_list()
            self._error(exc)
        self._background(job, done, failed)

    def _finish_activity(self):
        self.busy = bool(self.recorder or self.stopping or self.transcribing or self.importing or self.summary_folder)
        if not self.recorder and not self.stopping and not self.transcribing:
            self.resources(False)
        self._refresh_list()
        self._refresh_selected()
        self.on_change()

    def _stop_recording(self):
        if not self.recording or self.stopping:
            return
        self.stopping = True
        self.status.set("Finalisation des pistes…")
        def done(value):
            error = self.recorder.error
            self.recorder = None
            self.stopping = False
            self._finish_activity()
            if error:
                self._error(error)
        def failed(exc):
            self.stopping = False
            self._error(exc)
        self._background(self.recorder.stop, done, failed)

    def _resume(self):
        if self.busy or self.probe or not self.selected:
            return
        data = read_meeting(self.selected / "meeting.json")
        if data.get("imported_from") and not data["tracks"]:
            self.book.select(1)
            self.status.set("La transcription importée est prête. Cliquer Générer… dans Compte rendu.")
            return
        self._launch(self.selected)

    def _launch(self, folder, acquired=False, live=False):
        from wisper.meeting_worker import run_meeting
        self.save_pending()
        self.busy = True
        self.transcribing = True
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
                process = context.Process(target=run_meeting, args=(folder, self.root, config, cancel, live))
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
                if cancel.is_set() or process.exitcode != 0 or data.get("transcription_state", data["state"]) == "processing":
                    data["state"] = "cancelled" if cancel.is_set() else "error"
                    data["transcription_state"] = data["state"]
                    data["error"] = "Traitement interrompu. Les passages terminés sont conservés ; reprendre est possible."
                    write_json(folder / "meeting.json", data)
            except Exception as exc:
                data = read_meeting(folder / "meeting.json")
                data.update(state="error", transcription_state="error", error=str(exc))
                write_json(folder / "meeting.json", data)
                raise
            finally:
                if process and process.pid:
                    if process.is_alive():
                        process.terminate()
                        process.join()
                    process.close()
                self.process = None
            return folder
        def done(value):
            self.transcribing = False
            self._finish_activity()
        def failed(exc):
            self.transcribing = False
            self._finish_activity()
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

    def _selected_segment(self):
        if not self.selected or not self.segments.selection():
            raise ValueError("Sélectionner un passage de la transcription.")
        data = read_meeting(self.selected / "meeting.json")
        segment = next(s for s in data["segments"] if s["id"] == self.segments.selection()[0])
        return data, segment

    def _editable(self):
        if self.busy and self.selected == self.active_folder:
            if self.publish:
                self._ask({"kind": "message", "title": "Traitement en cours", "text": "Attendre la fin ou annuler le traitement avant de corriger."})
            else:
                messagebox.showinfo("Traitement en cours", "Attendre la fin ou annuler le traitement avant de corriger.", parent=self._parent())
            return False
        return self.selected is not None

    def _listen(self):
        try:
            data, segment = self._selected_segment()
            if not segment.get("file"):
                raise ValueError("Ce passage provient d’une transcription importée, sans audio associé.")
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
        if self.publish:
            self._edit_rune(folder, data, segment)
            return
        win = window("Corriger le passage", "740x500")
        self._attach(win)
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

    def _edit_rune(self, folder, data, segment):
        """Correct or reassign a passage in Rune, saved as the tkinter dialog saves it."""
        def answer(a):
            if a.get("action") != "save" or (self.busy and folder == self.active_folder):
                return False
            try:
                key, new_name = a.get("speaker"), (a.get("new_speaker") or "").strip()
                if new_name:
                    key = "manual_" + uuid.uuid4().hex[:8]
                    data["speakers"][key] = {"name": new_name, "embeddings": []}
                if key not in data["speakers"]:
                    return True
                current = read_meeting(folder / "meeting.json")
                current["speakers"].setdefault(key, data["speakers"][key])
                if a.get("merge") is True and key != segment["speaker"]:
                    for other in current["segments"]:
                        if other["speaker"] == segment["speaker"] and other["id"] != segment["id"]:
                            edit_segment(current, other["id"], other["text"], key)
                edit_segment(current, segment["id"], a.get("text", segment["text"]), key)
                if segment.get("duplicate_of") and a.get("include") is True:
                    edited = next(s for s in current["segments"] if s["id"] == segment["id"])
                    edited["include_duplicate"] = True
                    edited.pop("duplicate_of", None)
                write_json(folder / "meeting.json", current)
                self._refresh_selected()
            except (ValueError, OSError) as exc:
                self._error(exc)
            return False
        speakers = [{"key": key, "label": value["name"] + " — " + key} for key, value in data["speakers"].items()]
        self._ask({"kind": "edit", "title": "Corriger le passage", "text": segment["text"], "speakers": speakers,
                   "speaker": segment["speaker"], "duplicate": bool(segment.get("duplicate_of"))}, answer)

    def _name_rune(self):
        """Name a speaker in Rune, then offer to remember the voice, as the tkinter dialogs do."""
        try:
            data, segment = self._selected_segment()
        except ValueError as exc:
            self._error(exc)
            return
        folder, speaker = self.selected, data["speakers"][segment["speaker"]]
        def finish():
            data["summary_stale"] = True
            write_json(folder / "meeting.json", data)
            self._refresh_selected()
        def remember(answer, name, vectors):
            try:
                if answer.get("ok") is True:
                    # A corrected identification must never poison the previously matched profile.
                    previous = VoiceProfiles().load().get(speaker.get("profile_id"), {})
                    key = speaker.get("profile_id") if previous.get("name") == name else None
                    speaker["profile_id"] = VoiceProfiles().remember(name, vectors, EMBEDDING_MODEL, key)
                finish()
            except (ValueError, OSError) as exc:
                self._error(exc)
            return False
        def named(answer):
            name = (answer.get("name") or "").strip()
            if not name:
                return False
            try:
                speaker["name"] = name
                vectors = enrollment_vectors(data, segment["speaker"])
                if vectors:
                    self._ask({"kind": "confirm", "title": "Mémoriser la voix", "ok": "Mémoriser",
                               "text": "Reconnaître cette voix lors des prochaines réunions sur ce PC ?"},
                              lambda b: remember(b, name, vectors))
                else:
                    finish()
            except (ValueError, OSError) as exc:
                self._error(exc)
            return False
        self._ask({"kind": "name", "title": "Nommer l’intervenant", "text": "Nom pour tous ses passages dans cette réunion",
                   "name": speaker["name"]}, named)

    def _name_speaker(self):
        if not self._editable():
            return
        if self.publish:
            self._name_rune()
            return
        try:
            data, segment = self._selected_segment()
            speaker = data["speakers"][segment["speaker"]]
            name = simpledialog.askstring("Nommer l’intervenant", "Nom pour tous ses passages dans cette réunion", initialvalue=speaker["name"], parent=self._parent())
            if not name or not name.strip():
                return
            speaker["name"] = name.strip()
            vectors = enrollment_vectors(data, segment["speaker"])
            if vectors and messagebox.askyesno("Mémoriser la voix", "Reconnaître cette voix lors des prochaines réunions sur ce PC ?", parent=self._parent()):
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
        continuous = self.selected == self.active_folder and (self.recording or self.transcribing)
        if self.summary_folder or (self.busy and not continuous) or self.probe or not self.selected:
            return
        self.save_pending()
        data = read_meeting(self.selected / "meeting.json")
        config = self.get_config()
        if data["state"] != "ready" and not continuous:
            self._error("Terminer la transcription avant de générer le compte rendu.")
            return
        if not config.summary_base_url or not config.summary_model:
            self._error("Renseigner URL et modèle dans Paramètres > Compte rendu.")
            return
        from wisper.shared.api_key.load_api_key import load_api_key
        try:
            key = load_api_key(config.summary_base_url)
        except (OSError, ValueError) as exc:
            self._error(exc)
            return
        folder = self.selected
        if data.get("summary_text"):
            question = ("Régénérer", "Remplacer le compte rendu et ses corrections par une nouvelle synthèse ?")
            if self.publish:
                def regenerate(answer):
                    if answer.get("ok") is True:
                        self._generate_from(folder, config, key)
                    return False
                self._ask({"kind": "confirm", "title": question[0], "text": question[1], "ok": "Remplacer", "danger": True}, regenerate)
                return
            if not messagebox.askyesno(*question, parent=self._parent()):
                return
        self._generate_from(folder, config, key)

    def _generate_from(self, folder, config, key):
        if self.summary_folder or self._closing.is_set():
            return  # another preparation started while the replacement was being confirmed
        self.busy, self.active_folder = True, folder
        self.summary_folder = folder
        self._refresh_selected()
        self.cancel.clear()
        self.summary_status.set("Préparation du CR · chaque requête sera présentée avant envoi")
        def job():
            return follow_minutes(folder, config, key, self.cancel,
                                  lambda value: self.schedule(lambda: self.summary_status.set(value)),
                                  lambda payload: self._approve_minutes(config, payload))
        def done(result):
            self.summary_folder = None
            if self.cancel.is_set():
                self.summary_status.set("Génération annulée")
                self._finish_activity()
                return
            try:
                current = read_meeting(folder / "meeting.json")
                current["minutes"] = result
                current["summary_text"] = minutes_text(current, result)
                current["summary_stale"] = False
                write_json(folder / "meeting.json", current)
            except (OSError, ValueError) as exc:
                self._error(exc)
            else:
                if self.selected == folder:
                    self.book.select(1)
                self.summary_status.set("Compte rendu prêt à relire et à copier dans Outlook.")
            finally:
                self._finish_activity()
        def failed(exc):
            self.summary_folder = None
            self._finish_activity()
            self.summary_status.set(str(exc))
            if not isinstance(exc, InterruptedError):
                self._error(exc)
        self._background(job, done, failed, wait_on_close=False)

    def _approve_minutes(self, config, payload, *, translation=False):
        completed = threading.Event()
        accepted = [False]
        shown = {}
        def prompt():
            if self._closing.is_set() or self.cancel.is_set():
                completed.set()
                return
            title = "Confirmer la traduction" if translation else "Confirmer la requête de compte rendu"
            purpose = ("La traduction demandée sera sauvegardée séparément du CR original.\n" if translation else
                       "Le CR sera rédigé dans la langue dominante de la transcription.\n")
            text = (f"Destination : {config.summary_base_url}\nModèle : {config.summary_model}\n" + purpose +
                    "Relire la section ou la synthèse à envoyer. L’audio et les empreintes vocales restent locaux. "
                    + ("L’enregistrement et la transcription continuent pendant cette confirmation." if not translation else ""))
            if self.publish:
                def answer(a):
                    accepted[0] = a.get("send") is True  # anything but an explicit Envoyer refuses
                    completed.set()
                    return False
                shown["id"] = self._ask({"kind": "approve", "title": title, "text": text, "body": payload,
                                         "stop": "Annuler la traduction" if translation else "Arrêter la préparation du CR"},
                                        answer)["id"]
                return
            dialog = window(title, "850x600")
            self._attach(dialog)
            # Keep Stop recording accessible while an API request awaits review.
            ttk.Label(dialog, text=text, wraplength=780).pack(padx=16, pady=16)
            preview = text_area(dialog)
            preview.insert("1.0", payload)
            preview.configure(state="disabled")
            preview.pack(fill="both", expand=True, padx=16)
            def finish(confirmed=False):
                accepted[0] = confirmed
                completed.set()
                dialog.destroy()
            dialog.protocol("WM_DELETE_WINDOW", finish)
            def check_cancel():
                if not dialog.winfo_exists():
                    return
                if completed.is_set() or self.cancel.is_set() or self._closing.is_set():
                    finish()
                else:
                    dialog.after(200, check_cancel)
            dialog.after(200, check_cancel)
            ttk.Button(dialog, text="Annuler la traduction" if translation else "Arrêter la préparation du CR", command=finish).pack(pady=(12, 0))
            ttk.Button(dialog, text="Envoyer cette requête", command=lambda: finish(True)).pack(pady=16)
        self.schedule(prompt)
        while not completed.wait(.1):
            if self.cancel.is_set() or self._closing.is_set():
                completed.set()
                if shown:
                    self.schedule(lambda: self._dismiss(shown["id"]))
                return False
        return accepted[0]

    def _translate(self):
        if self.busy or self.probe or not self.selected:
            return
        self.save_pending()
        data = read_meeting(self.selected / "meeting.json")
        if data["state"] != "ready" or not data.get("summary_text", "").strip():
            self._error("Terminer le compte rendu avant de demander une traduction.")
            return
        folder = self.selected
        if self.publish:
            self._translate_rune(folder, data)
            return
        win = window("Traduire le compte rendu", "720x480")
        self._attach(win)
        win.grab_set()
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        form = ttk.Frame(win, padding=20)
        form.pack(fill="both", expand=True)
        ttk.Label(form, text="La traduction sera un document séparé. L’original restera disponible.\n"
                  "Chaque requête API sera présentée avant envoi.", wraplength=640).pack(anchor="w", pady=(0, 16))
        ttk.Label(form, text="Langue cible").pack(anchor="w")
        target = tk.StringVar()
        choice = ttk.Combobox(form, textvariable=target, values=("English", "Français", "Deutsch", "Español", "Italiano", "Português"))
        choice.pack(fill="x", pady=8)
        choice.focus_set()
        saved = data.get("translation")
        if saved:
            def reopen():
                win.destroy()
                self._show_translation(saved, stale=saved["source_text"] != data["summary_text"])
            ttk.Button(form, text="Ouvrir la dernière traduction (" + saved["target"] + ")",
                       command=reopen).pack(anchor="w", pady=12)
        def start():
            if not target.get().strip():
                choice.focus_set()
                return
            language = target.get().strip()
            win.destroy()
            self._start_translation(folder, language)
        ttk.Button(form, text="Préparer la traduction…", command=start).pack(anchor="e", pady=16)

    def _translate_rune(self, folder, data):
        saved = data.get("translation")
        def answer(a):
            action = a.get("action")
            if action == "start":
                language = (a.get("target") or "").strip()
                if not language:
                    return True
                self._start_translation(folder, language)
            elif action == "reopen" and saved:
                self._show_translation(saved, stale=saved["source_text"] != data["summary_text"])
            return False
        self._ask({"kind": "translate", "title": "Traduire le compte rendu",
                   "text": "La traduction sera un document séparé. L’original restera disponible.\n"
                           "Chaque requête API sera présentée avant envoi.",
                   "languages": ["English", "Français", "Deutsch", "Español", "Italiano", "Português"],
                   "last": saved["target"] if saved else None}, answer)

    def _start_translation(self, folder, target):
        if self.busy or self.probe or self._closing.is_set():
            return
        self.save_pending()
        config = self.get_config()
        if not config.summary_base_url or not config.summary_model:
            self._error("Renseigner URL et modèle dans Paramètres > Compte rendu.")
            return
        from wisper.shared.api_key.load_api_key import load_api_key
        try:
            data = read_meeting(folder / "meeting.json")
            if data["state"] != "ready" or not data.get("summary_text", "").strip():
                raise ValueError("Terminer le compte rendu avant de le traduire.")
            key = load_api_key(config.summary_base_url)
        except (OSError, ValueError) as exc:
            self._error(exc)
            return
        self.busy, self.active_folder, self.summary_folder = True, folder, folder
        self.cancel.clear()
        self._refresh_selected()
        def job():
            return translate_minutes(data["summary_text"], data.get("minutes", {}).get("labels"), target, config, key, self.cancel,
                                     lambda value: self.schedule(lambda: self.summary_status.set(value)),
                                     lambda payload: self._approve_minutes(config, payload, translation=True))
        def done(result):
            self.summary_folder = None
            try:
                if self.cancel.is_set():
                    self.summary_status.set("Traduction annulée")
                    return
                current = read_meeting(folder / "meeting.json")
                current["translation"] = result
                write_json(folder / "meeting.json", current)
                self.summary_status.set("Traduction prête · le compte rendu original est conservé.")
                self._show_translation(result, stale=result["source_text"] != current.get("summary_text"))
            except (OSError, ValueError) as exc:
                self._error(exc)
            finally:
                self._finish_activity()
        def failed(exc):
            self.summary_folder = None
            self._finish_activity()
            self.summary_status.set(str(exc))
            if not isinstance(exc, InterruptedError):
                self._error(exc)
        self._background(job, done, failed, wait_on_close=False)

    def _show_translation_rune(self, result, stale):
        def answer(a):
            try:
                if a.get("action") == "copy":
                    from wisper.shared.html_clipboard.copy_html import copy_html
                    copy_html(minutes_html(result["text"], result["labels"]), result["text"], self.tk_root.winfo_id())
                    return True
                if a.get("action") == "export" and a.get("path"):
                    Path(a["path"]).write_text('<!doctype html><html><head><meta charset="utf-8"></head><body>' +
                                               minutes_html(result["text"], result["labels"]) + "</body></html>", encoding="utf-8")
                    return True
            except (RuntimeError, OSError) as exc:
                self._error(exc)
                return True
            return False
        self._ask({"kind": "translation", "title": "Traduction — " + result["target"],
                   "text": "Traduction d’une version antérieure du CR." if stale else "Traduction séparée du CR original.",
                   "body": result["text"]}, answer)

    def _show_translation(self, result, stale=False):
        if self.publish:
            self._show_translation_rune(result, stale)
            return
        win = window("Traduction — " + result["target"], "900x650")
        self._attach(win)
        win.protocol("WM_DELETE_WINDOW", win.destroy)
        ttk.Label(win, text="Traduction d’une version antérieure du CR." if stale else "Traduction séparée du CR original.",
                  wraplength=820).pack(anchor="w", padx=16, pady=12)
        text = text_area(win)
        text.insert("1.0", result["text"])
        text.configure(state="disabled")
        text.pack(fill="both", expand=True, padx=16)
        def copy():
            from wisper.shared.html_clipboard.copy_html import copy_html
            try:
                copy_html(minutes_html(result["text"], result["labels"]), result["text"], win.winfo_id())
            except (RuntimeError, OSError) as exc:
                self._error(exc)
        def export():
            path = filedialog.asksaveasfilename(parent=win, defaultextension=".html", filetypes=[("Traduction HTML", "*.html")])
            if path:
                try:
                    Path(path).write_text('<!doctype html><html><head><meta charset="utf-8"></head><body>' +
                                         minutes_html(result["text"], result["labels"]) + "</body></html>", encoding="utf-8")
                except OSError as exc:
                    self._error(exc)
        buttons = ttk.Frame(win, padding=16)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Copier pour Outlook", command=copy).pack(side="left")
        ttk.Button(buttons, text="Exporter HTML…", command=export).pack(side="left", padx=8)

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
        from wisper.shared.html_clipboard.copy_html import copy_html
        text = self.summary.get("1.0", "end-1c").strip()
        if text:
            try:
                self._save_summary()
                labels = read_meeting(self.selected / "meeting.json").get("minutes", {}).get("labels")
                copy_html(minutes_html(text, labels), text, self.win.winfo_id())
                self.status.set("Mail copié avec sa mise en forme. Coller dans un nouveau message Outlook.")
            except (RuntimeError, OSError) as exc:
                self._error(exc)

    def _export(self, path=None):
        text = self.summary.get("1.0", "end-1c").strip()
        if text:
            if path is None:
                if self.publish:
                    return  # Rune opens the native save dialog itself and sends meeting.export with the path
                path = filedialog.asksaveasfilename(parent=self._parent(), defaultextension=".html", filetypes=[("Mail HTML", "*.html")])
            if path:
                try:
                    self._save_summary()
                    labels = read_meeting(self.selected / "meeting.json").get("minutes", {}).get("labels")
                    Path(path).write_text('<!doctype html><html><head><meta charset="utf-8"></head><body>' + minutes_html(text, labels) + "</body></html>", encoding="utf-8")
                except OSError as exc:
                    self._error(exc)

    def _delete(self):
        if not self._editable():
            return
        folder = self.selected
        question = ("Supprimer la réunion", "Supprimer cette réunion, ses pistes audio et son compte rendu ?")
        if self.publish:
            def answer(a):
                if a.get("ok") is True and not (self.busy and folder == self.active_folder):
                    self._delete_now(folder)
                return False
            self._ask({"kind": "confirm", "title": question[0], "text": question[1], "ok": "Supprimer", "danger": True}, answer)
        elif messagebox.askyesno(*question, parent=self._parent()):
            self._delete_now(folder)

    def _delete_now(self, folder):
        try:
            delete_meeting(folder)
        except OSError as exc:
            self._error(exc)
            return
        if self.active_folder == folder:
            self.active_folder = None
        if self.selected == folder:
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
