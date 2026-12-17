from __future__ import annotations

from dataclasses import replace
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from wisper.shared.api_key.load_api_key import load_api_key
from wisper.shared.api_key.save_summary_settings import save_summary_settings
from wisper.shared.http.check_api_url import check_api_url
from wisper.windows_ui import scroll_form, window

SECTIONS = {
    "Général": [("hotkey", "Raccourci de dictée"), ("microphone_device", "Micro de dictée (nom sounddevice, vide = défaut)"),
                 ("log_level", "Niveau des journaux")],
    "Dictée": [("backend", "Moteur"), ("cohere_model", "Modèle Cohere"),
                ("transcript_mode", "Mode du texte"), ("live_preview", "Afficher l’aperçu"),
                ("partial_interval_sec", "Intervalle de l’aperçu (s)"), ("realtime_typing", "Découper en phrases"),
                ("silence_sec", "Durée du silence, sans aperçu (s)"), ("silence_threshold", "Seuil du silence, sans aperçu"),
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
LABELS = {key: label for fields in SECTIONS.values() for key, label in fields}
NOTES = {
    "Dictée": "La langue est détectée automatiquement. Le texte reste dans la langue parlée, sans traduction.",
    "Réunions": "Les périphériques se choisissent aussi dans Enregistrer une réunion.\n"
                "Transcription locale pendant la réunion, par lots de 10 secondes. "
                "Langue détectée automatiquement, sans traduction. Dictée suspendue pendant la réunion et son traitement.",
    "Compte rendu": "Le CR est rédigé automatiquement dans la langue dominante de la transcription.\n"
                    "Le bouton Générer présente le texte et la destination avant envoi. "
                    "Une API locale peut fonctionner sans clé. Les données vocales restent sur le PC.\n"
                    "Le réseau utilise les paramètres de proxy Windows / les variables HTTP_PROXY et HTTPS_PROXY.",
    "Assistant": "Comprend « nova ouvre … » / « nova ferme … » et choisit l’application. HTTPS obligatoire, "
                 "sauf pour un serveur local (Ollama, LM Studio…), qui accepte n’importe quelle clé.",
}
# Stored in launcher.json by the App Launcher, not in config.yaml.
ASSISTANT = [("assistant_base_url", "URL API compatible OpenAI (…/v1)", "base_url"), ("assistant_model", "Identifiant du modèle", "model")]
SAVED = "Enregistré. Réunions/API : prochaine utilisation. Dictée/raccourci : redémarrer Nova."


def model_statuses(root) -> str:
    from wisper.meeting_models import DIRECTORY
    from wisper.engines.assets.cohere_dir import cohere_dir
    from wisper.engines.assets.validate_model import validate_model
    statuses = []
    for variant in ("nano", "2.0"):
        try:
            validate_model(root / cohere_dir(variant), "cohere", variant)
            status = "installé"
        except FileNotFoundError:
            status = "à installer"
        statuses.append(f"Cohere {variant} : {status}")
    statuses.append("Voix : " + ("installées" if (root / DIRECTORY / "embedding.onnx").exists() else "à installer"))
    return ("\n".join(statuses) + "\n\nInstallation explicite depuis le projet :\n"
            "python scripts/download_model.py --model 2.0\npython scripts/download_meeting_models.py")


class SettingsWindow:
    def __init__(self, schedule, config_path, get_config, apply_config, root, on_notes, on_launcher, startup_cmd=None,
                 publish=None, launcher=None):
        self.schedule, self.path, self.get_config, self.apply_config = schedule, config_path, get_config, apply_config
        self.root, self.on_notes, self.on_launcher, self.startup_cmd = root, on_notes, on_launcher, startup_cmd
        self.publish = publish  # set when the Rune UI draws the window; the API key never goes there
        self.launcher = launcher  # the App Launcher: its assistant settings get a tab of their own in Rune
        self.win = None

    def open_window(self, tab: str | None = None):
        """`tab`: a section title to show first (the Applications window opens "Assistant")."""
        self.schedule((lambda: self.publish(dict(self.public_state(), tab=tab))) if self.publish else self._open)

    def public_state(self) -> dict:
        cfg = self.get_config()
        sections = []
        for title, fields in SECTIONS.items():
            items = []
            for key, label in fields:
                value = getattr(cfg, key)
                kind = "bool" if isinstance(value, bool) else "choice" if key in CHOICES else "text"
                items.append({"key": key, "label": label, "kind": kind, "value": value if kind == "bool" else str(value),
                              "choices": list(CHOICES.get(key, ()))})
            sections.append({"title": title, "fields": items,
                             "note": model_statuses(self.root) if title == "Modèles" else NOTES.get(title, "")})
        state = {"sections": sections, "has_key": False, "startup": None, "open": True, "status": None}
        if self.launcher:
            llm = self.launcher.public_state(False)["llm"]
            sections.append({"title": "Assistant", "note": NOTES["Assistant"], "fields": [
                {"key": key, "label": label, "kind": "text", "value": llm[name], "choices": []} for key, label, name in ASSISTANT]})
            state["assistant_has_key"] = llm["has_key"]
        try:
            state["has_key"] = bool(load_api_key(cfg.summary_base_url))
        except (OSError, ValueError) as exc:
            state["status"] = {"text": str(exc), "ok": False}
        if self.startup_cmd:
            from wisper.shared.windows_startup.startup_enabled import startup_enabled
            state["startup"] = startup_enabled()
        return state

    def save(self, values: dict, api_key: str | None = None, startup: bool | None = None,
             assistant_key: str | None = None) -> None:
        """Rune's Enregistrer: no new key keeps the stored one; an empty string removes it."""
        try:
            if self.launcher and ASSISTANT[0][0] in values:
                try:
                    check_api_url(str(values[ASSISTANT[0][0]]).strip())  # the key goes there: same rules as Compte rendu
                except ValueError as exc:
                    raise ValueError(f"Assistant : {exc}") from None
            key = self._apply(values, api_key, startup)
        except (ValueError, TypeError, OSError, RuntimeError) as exc:
            self.publish({"status": {"text": str(exc), "ok": False}})
            return
        state = {"status": {"text": SAVED, "ok": True}, "has_key": bool(key)}
        if self.launcher and ASSISTANT[0][0] in values:
            base_url, model = (str(values.get(key, "")) for key, _, _ in ASSISTANT)
            if not self.launcher.save_llm(base_url, model, assistant_key):
                state["status"] = {"text": "Assistant : réglages non enregistrés (launcher.json).", "ok": False}
            state["assistant_has_key"] = self.launcher.public_state(False)["llm"]["has_key"]
        self.publish(state)

    def _apply(self, values: dict, api_key: str | None, startup: bool | None) -> str:
        original = self.get_config()
        converted = {}
        for key, value in values.items():
            if key not in LABELS:
                continue
            kind = type(getattr(original, key))
            try:
                if (kind is bool) != isinstance(value, bool) or (key in CHOICES and value not in CHOICES[key]):
                    raise ValueError
                converted[key] = kind(value)
            except (TypeError, ValueError):
                raise ValueError(f"{LABELS[key]} : valeur invalide « {value} ».") from None
        cfg = replace(original, **converted)
        import keyboard
        try:
            keyboard.key_to_scan_codes(cfg.hotkey)
        except ValueError:
            raise ValueError(f"{LABELS['hotkey']} : touche inconnue « {cfg.hotkey} ».") from None
        if api_key is None:
            try:
                api_key = load_api_key(original.summary_base_url)
            except ValueError:
                api_key = ""  # bound to another URL: dropped, as the tkinter window does
        key = api_key.strip()
        save_summary_settings(self.path, cfg, key)
        self.apply_config(cfg)
        if self.startup_cmd and startup is not None:
            from wisper.shared.windows_startup.set_startup import set_startup
            set_startup(self.startup_cmd if startup else None)
        return key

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

    def _choose_folder(self):
        path = filedialog.askdirectory(parent=self.win)
        if path:
            self.variables["meeting_directory"].set(path)

    def close(self):
        if self.win and self.win.winfo_exists():
            self.win.destroy()

    def _save(self):
        try:
            self._apply({key: variable.get() for key, variable in self.variables.items()}, self.api_key.get(), self.startup.get())
            self.original = self.get_config()
            self.status.set(SAVED)
        except (ValueError, TypeError, OSError, RuntimeError) as exc:
            messagebox.showerror("Paramètres", str(exc), parent=self.win)
