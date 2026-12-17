from pathlib import Path
from tkinter import filedialog, ttk

from wisper.meetings.summary.render.minutes_html import minutes_html
from wisper.ui.tk.windows_ui.text_area import text_area
from wisper.ui.tk.windows_ui.window import window


def _show_translation(self, result, stale=False):
    if self.publish:
        self._show_translation_rune(result, stale)
        return
    win = window("Traduction — " + result["target"], "900x650")
    self._attach(win)
    win.protocol("WM_DELETE_WINDOW", win.destroy)
    ttk.Label(win, text="Traduction d’une version antérieure du CR." if stale else "Traduction séparée du CR original.",
              wraplength=820).pack(anchor="w", padx=16, pady=12)
    text = text_area(win)
    text.insert("1.0", result["text"])
    text.configure(state="disabled")
    text.pack(fill="both", expand=True, padx=16)
    def copy():
        from wisper.shared.html_clipboard.copy_html import copy_html
        try:
            copy_html(minutes_html(result["text"], result["labels"]), result["text"], win.winfo_id())
        except (RuntimeError, OSError) as exc:
            self._error(exc)
    def export():
        path = filedialog.asksaveasfilename(parent=win, defaultextension=".html", filetypes=[("Traduction HTML", "*.html")])
        if path:
            try:
                Path(path).write_text('<!doctype html><html><head><meta charset="utf-8"></head><body>' +
                                     minutes_html(result["text"], result["labels"]) + "</body></html>", encoding="utf-8")
            except OSError as exc:
                self._error(exc)
    buttons = ttk.Frame(win, padding=16)
    buttons.pack(fill="x")
    ttk.Button(buttons, text="Copier pour Outlook", command=copy).pack(side="left")
    ttk.Button(buttons, text="Exporter HTML…", command=export).pack(side="left", padx=8)
