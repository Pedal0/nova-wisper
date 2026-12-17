from tkinter import ttk
import tkinter as tk

from wisper.meetings.store.read_meeting import read_meeting
from wisper.ui.tk.windows_ui.window import window


def _translate(self):
    if self.busy or self.probe or not self.selected:
        return
    self.save_pending()
    data = read_meeting(self.selected / "meeting.json")
    if data["state"] != "ready" or not data.get("summary_text", "").strip():
        self._error("Terminer le compte rendu avant de demander une traduction.")
        return
    folder = self.selected
    if self.publish:
        self._translate_rune(folder, data)
        return
    win = window("Traduire le compte rendu", "720x480")
    self._attach(win)
    win.grab_set()
    win.protocol("WM_DELETE_WINDOW", win.destroy)
    form = ttk.Frame(win, padding=20)
    form.pack(fill="both", expand=True)
    ttk.Label(form, text="La traduction sera un document séparé. L’original restera disponible.\n"
              "Chaque requête API sera présentée avant envoi.", wraplength=640).pack(anchor="w", pady=(0, 16))
    ttk.Label(form, text="Langue cible").pack(anchor="w")
    target = tk.StringVar()
    choice = ttk.Combobox(form, textvariable=target, values=("English", "Français", "Deutsch", "Español", "Italiano", "Português"))
    choice.pack(fill="x", pady=8)
    choice.focus_set()
    saved = data.get("translation")
    if saved:
        def reopen():
            win.destroy()
            self._show_translation(saved, stale=saved["source_text"] != data["summary_text"])
        ttk.Button(form, text="Ouvrir la dernière traduction (" + saved["target"] + ")",
                   command=reopen).pack(anchor="w", pady=12)
    def start():
        if not target.get().strip():
            choice.focus_set()
            return
        language = target.get().strip()
        win.destroy()
        self._start_translation(folder, language)
    ttk.Button(form, text="Préparer la traduction…", command=start).pack(anchor="e", pady=16)
