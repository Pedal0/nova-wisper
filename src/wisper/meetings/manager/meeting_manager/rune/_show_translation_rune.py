from pathlib import Path

from wisper.meetings.summary.render.minutes_html import minutes_html


def _show_translation_rune(self, result, stale):
    def answer(a):
        try:
            if a.get("action") == "copy":
                from wisper.shared.html_clipboard.copy_html import copy_html
                copy_html(minutes_html(result["text"], result["labels"]), result["text"], self.tk_root.winfo_id())
                return True
            if a.get("action") == "export" and a.get("path"):
                Path(a["path"]).write_text('<!doctype html><html><head><meta charset="utf-8"></head><body>' +
                                           minutes_html(result["text"], result["labels"]) + "</body></html>", encoding="utf-8")
                return True
        except (RuntimeError, OSError) as exc:
            self._error(exc)
            return True
        return False
    self._ask({"kind": "translation", "title": "Traduction — " + result["target"],
               "text": "Traduction d’une version antérieure du CR." if stale else "Traduction séparée du CR original.",
               "body": result["text"]}, answer)
