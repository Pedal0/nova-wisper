from pathlib import Path
from tkinter import filedialog

from wisper.meetings.summary.render.minutes_html import minutes_html
from wisper.meetings.store.read_meeting import read_meeting


def _export(self, path=None):
    text = self.summary.get("1.0", "end-1c").strip()
    if text:
        if path is None:
            if self.publish:
                return  # Rune opens the native save dialog itself and sends meeting.export with the path
            path = filedialog.asksaveasfilename(parent=self._parent(), defaultextension=".html", filetypes=[("Mail HTML", "*.html")])
        if path:
            try:
                self._save_summary()
                labels = read_meeting(self.selected / "meeting.json").get("minutes", {}).get("labels")
                Path(path).write_text('<!doctype html><html><head><meta charset="utf-8"></head><body>' + minutes_html(text, labels) + "</body></html>", encoding="utf-8")
            except OSError as exc:
                self._error(exc)
