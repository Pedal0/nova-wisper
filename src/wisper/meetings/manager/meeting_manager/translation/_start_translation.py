from wisper.meetings.store.read_meeting import read_meeting
from wisper.meetings.summary.translation.translate_minutes import translate_minutes
from wisper.shared.files.write_json import write_json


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
