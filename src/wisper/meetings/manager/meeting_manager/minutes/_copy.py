from wisper.meetings.summary.render.minutes_html import minutes_html
from wisper.meetings.store.read_meeting import read_meeting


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
