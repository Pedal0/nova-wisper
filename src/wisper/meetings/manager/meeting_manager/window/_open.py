from tkinter import ttk

from wisper.meetings.manager.stand_ins._book import _Book
from wisper.meetings.manager.stand_ins._button import _Button
from wisper.meetings.manager.stand_ins._text import _Text
from wisper.meetings.manager.stand_ins._tree import _Tree
from wisper.meetings.manager.stand_ins._window import _Window
from wisper.ui.tk.windows_ui.text_area import text_area
from wisper.ui.tk.windows_ui.window import window


def _open(self):
    if self.publish:
        if not self.win:
            self.win = _Window(self.tk_root)
            self.list, self.segments, self.summary, self.book = _Tree(), _Tree(), _Text(), _Book()
            self.record_button, self.import_button = _Button(), _Button()
            self.meters = {"microphone": {}, "system": {}}
            from wisper.meetings.importing.constants import MEDIA_FORMATS, TEXT_FORMATS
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
