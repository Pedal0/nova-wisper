from tkinter import ttk
import threading

from wisper.ui.tk.windows_ui.text_area import text_area
from wisper.ui.tk.windows_ui.window import window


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
