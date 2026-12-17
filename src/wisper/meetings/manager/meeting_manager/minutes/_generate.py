from tkinter import messagebox

from wisper.meetings.store.read_meeting import read_meeting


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
