import tkinter as tk
from tkinter import messagebox, ttk

from wisper.settings.constants import CHOICES, NOTES, SECTIONS
from wisper.settings.model_statuses import model_statuses
from wisper.shared.api_key.load_api_key import load_api_key
from wisper.ui.tk.windows_ui.scroll_form import scroll_form
from wisper.ui.tk.windows_ui.window import window


def _open(self):
    if self.win and self.win.winfo_exists():
        self.win.deiconify()
        self.win.lift()
        return
    self.original = self.get_config()
    self.win = window("Nova — Paramètres")
    self.win.protocol("WM_DELETE_WINDOW", self.close)
    book = ttk.Notebook(self.win)
    book.pack(fill="both", expand=True, padx=12, pady=12)
    self.variables = {}
    for title, fields in SECTIONS.items():
        page = ttk.Frame(book)
        book.add(page, text=title)
        form = scroll_form(page)
        for row, (name, label) in enumerate(fields):
            value = getattr(self.original, name)
            variable = tk.BooleanVar(value=value) if isinstance(value, bool) else tk.StringVar(value=str(value))
            self.variables[name] = variable
            ttk.Label(form, text=label, wraplength=300).grid(row=row, column=0, sticky="w", padx=(0, 20), pady=9)
            if isinstance(value, bool):
                widget = ttk.Checkbutton(form, variable=variable)
            elif name in CHOICES:
                widget = ttk.Combobox(form, textvariable=variable, values=CHOICES[name], state="readonly")
            else:
                widget = ttk.Entry(form, textvariable=variable)
            widget.grid(row=row, column=1, sticky="ew", pady=9)
        row = len(fields)
        if title == "Dictée":
            ttk.Label(form, text=NOTES[title], wraplength=650).grid(row=row, column=0, columnspan=2, sticky="w", pady=18)
        if title == "Général":
            from wisper.shared.windows_startup.startup_enabled import startup_enabled
            self.startup = tk.BooleanVar(value=startup_enabled())
            ttk.Checkbutton(form, text="Démarrer avec Windows", variable=self.startup,
                            state="normal" if self.startup_cmd else "disabled").grid(row=row, column=0, columnspan=2, sticky="w", pady=16)
            ttk.Button(form, text="Notes", command=self.on_notes).grid(row=row + 1, column=0, sticky="w")
            ttk.Button(form, text="Gérer App Launcher", command=self.on_launcher).grid(row=row + 1, column=1, sticky="w")
        if title == "Réunions":
            ttk.Button(form, text="Choisir le dossier…", command=self._choose_folder).grid(row=row, column=1, sticky="w")
            ttk.Label(form, text=NOTES[title], wraplength=650).grid(row=row + 1, column=0, columnspan=2, sticky="w", pady=20)
        if title == "Modèles":
            ttk.Label(form, text=model_statuses(self.root), wraplength=650).grid(row=row, column=0, columnspan=2, sticky="w", pady=18)
        if title == "Compte rendu":
            self.api_key = tk.StringVar()
            try:
                self.api_key.set(load_api_key(self.original.summary_base_url))
            except (OSError, ValueError) as exc:
                messagebox.showerror("Clé API", str(exc), parent=self.win)
            ttk.Label(form, text="Clé API (protégée par Windows)").grid(row=row, column=0, sticky="w", pady=12)
            ttk.Entry(form, textvariable=self.api_key, show="•").grid(row=row, column=1, sticky="ew")
            ttk.Label(form, text=NOTES[title], wraplength=650).grid(row=row + 1, column=0, columnspan=2, sticky="w", pady=18)
    self.status = tk.StringVar(value="Réunions/API : prochaine utilisation. Dictée/raccourci : redémarrer Nova.")
    footer = ttk.Frame(self.win, padding=12)
    footer.pack(side="bottom", fill="x", before=book)
    ttk.Label(footer, textvariable=self.status, wraplength=600).pack(side="left", fill="x", expand=True)
    ttk.Button(footer, text="Enregistrer", command=self._save).pack(side="right")
