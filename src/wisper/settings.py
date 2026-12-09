from __future__ import annotations

from dataclasses import replace
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from wisper.meeting_store import VoiceProfiles, user_data_dir, write_json
from wisper.secrets import load_api_key, save_summary_settings
from wisper.windows_ui import scroll_form, window

SECTIONS = {
    "Général": [("hotkey", "Raccourci de dictée"), ("microphone_device", "Micro de dictée (nom sounddevice, vide = défaut)"),
                 ("log_level", "Niveau des journaux")],
    "Dictée": [("backend", "Moteur"), ("cohere_model", "Modèle Cohere"),
                ("transcript_mode", "Mode du texte"), ("live_preview", "Afficher l’aperçu"),
                ("partial_interval_sec", "Intervalle de l’aperçu (s)"), ("realtime_typing", "Découper aux pauses"),
                ("silence_sec", "Durée du silence (s)"), ("silence_threshold", "Seuil du silence"),
                ("max_chunk_sec", "Durée maximale d’une phrase (s)"), ("inject_min_chars", "Minimum de caractères"),
                ("overlay_width", "Largeur de l’overlay (px)"), ("fallback_to_parakeet", "Repli local Parakeet")],
    "Réunions": [("meeting_microphone", "Microphone (vide = défaut Windows)"),
                  ("meeting_output", "Son PC : sortie à enregistrer"), ("meeting_directory", "Dossier des réunions (vide = profil utilisateur)"),
                  ("meeting_model", "Modèle de transcription")],
    "Modèles": [("device", "Calcul"), ("num_threads", "Threads CPU"), ("model_dir", "Dossier Parakeet"),
                ("cohere_model_dir", "Dossier Cohere dictée (vide = automatique)")],
    "Compte rendu": [("summary_base_url", "URL API compatible OpenAI (…/v1)"), ("summary_model", "Identifiant du modèle"),
                     ("summary_timeout", "Délai maximal par requête (s)")],
}
CHOICES = {"backend": ("cohere", "parakeet"), "cohere_model": ("nano", "2.0"), "meeting_model": ("2.0", "nano"),
           "device": ("cpu", "cuda"), "transcript_mode": ("clean", "verbatim"), "log_level": ("DEBUG", "INFO", "WARNING", "ERROR")}


class SettingsWindow:
    def __init__(self, schedule, config_path, get_config, apply_config, root, on_notes, on_launcher, startup_cmd=None):
        self.schedule, self.path, self.get_config, self.apply_config = schedule, config_path, get_config, apply_config
        self.root, self.on_notes, self.on_launcher, self.startup_cmd = root, on_notes, on_launcher, startup_cmd
        self.win = None

    def open_window(self):
        self.schedule(self._open)

    def _open(self):
        if self.win and self.win.winfo_exists():
            self.win.deiconify()
            self.win.lift()
            return
        self.original = self.get_config()
        self.win = window("Nova — Paramètres")
        self.win.protocol("WM_DELETE_WINDOW", self.win.destroy)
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
                ttk.Label(form, text="La langue est détectée automatiquement. Le texte reste dans la langue parlée, sans traduction.",
                          wraplength=650).grid(row=row, column=0, columnspan=2, sticky="w", pady=18)
            if title == "Général":
                from wisper.tray import startup_enabled
                self.startup = tk.BooleanVar(value=startup_enabled())
                ttk.Checkbutton(form, text="Démarrer avec Windows", variable=self.startup,
                                state="normal" if self.startup_cmd else "disabled").grid(row=row, column=0, columnspan=2, sticky="w", pady=16)
                ttk.Button(form, text="Notes", command=self.on_notes).grid(row=row + 1, column=0, sticky="w")
                ttk.Button(form, text="Gérer App Launcher", command=self.on_launcher).grid(row=row + 1, column=1, sticky="w")
            if title == "Réunions":
                ttk.Button(form, text="Choisir le dossier…", command=self._choose_folder).grid(row=row, column=1, sticky="w")
                ttk.Label(form, text="Les périphériques se choisissent aussi dans Enregistrer une réunion.\n"
                          "Transcription locale pendant la réunion, par lots de 10 secondes. "
                          "Langue détectée automatiquement, sans traduction. Dictée suspendue pendant la réunion et son traitement.",
                          wraplength=650).grid(row=row + 1, column=0, columnspan=2, sticky="w", pady=20)
            if title == "Modèles":
                from wisper.model_assets import cohere_dir, validate_model
                from wisper.meeting_models import DIRECTORY
                statuses = []
                for variant in ("nano", "2.0"):
                    try:
                        validate_model(self.root / cohere_dir(variant), "cohere", variant)
                        status = "installé"
                    except FileNotFoundError:
                        status = "à installer"
                    statuses.append(f"Cohere {variant} : {status}")
                statuses.append("Voix : " + ("installées" if (self.root / DIRECTORY / "embedding.onnx").exists() else "à installer"))
                ttk.Label(form, text="\n".join(statuses) + "\n\nInstallation explicite depuis le projet :\n"
                          "python scripts/download_model.py --model 2.0\npython scripts/download_meeting_models.py",
                          wraplength=650).grid(row=row, column=0, columnspan=2, sticky="w", pady=18)
            if title == "Compte rendu":
                self.api_key = tk.StringVar()
                try:
                    self.api_key.set(load_api_key(self.original.summary_base_url))
                except (OSError, ValueError) as exc:
                    messagebox.showerror("Clé API", str(exc), parent=self.win)
                ttk.Label(form, text="Clé API (protégée par Windows)").grid(row=row, column=0, sticky="w", pady=12)
                ttk.Entry(form, textvariable=self.api_key, show="•").grid(row=row, column=1, sticky="ew")
                ttk.Label(form, text="Le CR est rédigé automatiquement dans la langue dominante de la transcription.\n"
                          "Le bouton Générer présente le texte et la destination avant envoi. "
                          "Une API locale peut fonctionner sans clé. Les données vocales restent sur le PC.\n"
                          "Le réseau utilise les paramètres de proxy Windows / les variables HTTP_PROXY et HTTPS_PROXY.",
                          wraplength=650).grid(row=row + 1, column=0, columnspan=2, sticky="w", pady=18)
        self._voices_tab(book)
        self.status = tk.StringVar(value="Réunions/API : prochaine utilisation. Dictée/raccourci : redémarrer Nova.")
        footer = ttk.Frame(self.win, padding=12)
        footer.pack(fill="x")
        ttk.Label(footer, textvariable=self.status, wraplength=600).pack(side="left", fill="x", expand=True)
        ttk.Button(footer, text="Enregistrer", command=self._save).pack(side="right")

    def _choose_folder(self):
        path = filedialog.askdirectory(parent=self.win)
        if path:
            self.variables["meeting_directory"].set(path)

    def _voices_tab(self, book):
        page = ttk.Frame(book, padding=16)
        book.add(page, text="Voix")
        ttk.Label(page, text="Voix mémorisées sur ce PC. Les passages ambigus ne servent pas à créer un profil.", wraplength=700).pack(anchor="w", pady=(0, 12))
        tree = ttk.Treeview(page, columns=("name",), show="headings", selectmode="browse")
        tree.heading("name", text="Intervenant")
        tree.pack(fill="both", expand=True)
        store = VoiceProfiles()
        def refresh():
            tree.delete(*tree.get_children())
            try:
                profiles = store.load()
            except (ValueError, OSError, KeyError) as exc:
                messagebox.showerror("Voix", str(exc), parent=self.win)
                return
            for key, profile in profiles.items():
                tree.insert("", "end", iid=key, values=(profile["name"],))
        def remove():
            if tree.selection() and messagebox.askyesno("Supprimer la voix", "Oublier ce profil vocal pour les prochaines réunions ?", parent=self.win):
                store.delete(tree.selection()[0])
                refresh()
        def rename():
            if tree.selection():
                profiles = store.load()
                key = tree.selection()[0]
                name = simpledialog.askstring("Intervenant", "Nom", initialvalue=profiles[key]["name"], parent=self.win)
                if name and name.strip():
                    profiles[key]["name"] = name.strip()
                    write_json(store.path, {"version": 1, "profiles": profiles})
                    refresh()
        refresh()
        buttons = ttk.Frame(page)
        buttons.pack(fill="x", pady=12)
        ttk.Button(buttons, text="Renommer", command=rename).pack(side="left")
        ttk.Button(buttons, text="Oublier la voix", command=remove).pack(side="left", padx=8)
        ttk.Label(page, text="Stockage local : " + str(user_data_dir()), wraplength=700).pack(anchor="w")

    def _save(self):
        try:
            values = {}
            for key, variable in self.variables.items():
                original = getattr(self.original, key)
                values[key] = type(original)(variable.get())
            cfg = replace(self.original, **values)
            import keyboard
            keyboard.key_to_scan_codes(cfg.hotkey)
            save_summary_settings(self.path, cfg, self.api_key.get().strip())
            self.apply_config(cfg)
            self.original = cfg
            if self.startup_cmd:
                from wisper.tray import set_startup
                set_startup(self.startup_cmd if self.startup.get() else None)
            self.status.set("Enregistré. Réunions/API : prochaine utilisation. Redémarrer Nova pour la dictée et le raccourci.")
        except (ValueError, TypeError, OSError, RuntimeError) as exc:
            messagebox.showerror("Paramètres", str(exc), parent=self.win)
