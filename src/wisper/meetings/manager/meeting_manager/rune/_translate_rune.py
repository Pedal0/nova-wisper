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
