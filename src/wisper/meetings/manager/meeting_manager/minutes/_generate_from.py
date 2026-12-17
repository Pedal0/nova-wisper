from wisper.meetings.summary.minutes.follow_minutes import follow_minutes
from wisper.meetings.summary.render.minutes_text import minutes_text
from wisper.meetings.store.read_meeting import read_meeting
from wisper.shared.files.write_json import write_json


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
