from tkinter import simpledialog, ttk
import tkinter as tk
import uuid

from wisper.meetings.store.edit_segment import edit_segment
from wisper.meetings.store.read_meeting import read_meeting
from wisper.meetings.store.redirect_channels import redirect_channels
from wisper.ui.tk.windows_ui.text_area import text_area
from wisper.ui.tk.windows_ui.window import window
from wisper.shared.files.write_json import write_json


def _edit(self):
    if not self._editable():
        return
    try:
        data, segment = self._selected_segment()
    except ValueError as exc:
        self._error(exc)
        return
    folder = self.selected
    if self.publish:
        self._edit_rune(folder, data, segment)
        return
    win = window("Corriger le passage", "740x500")
    self._attach(win)
    win.grab_set()
    win.protocol("WM_DELETE_WINDOW", win.destroy)
    form = ttk.Frame(win, padding=16)
    form.pack(fill="both", expand=True)
    choices = {value["name"] + " — " + key: key for key, value in data["speakers"].items()}
    name = tk.StringVar(value=next(label for label, key in choices.items() if key == segment["speaker"]))
    ttk.Label(form, text="Attribuer à un intervenant existant (fusion) ou créer un nouvel intervenant (séparation)", wraplength=680).pack(anchor="w")
    select = ttk.Combobox(form, textvariable=name, values=list(choices), state="readonly")
    select.pack(fill="x", pady=10)
    def new():
        label = simpledialog.askstring("Nouvel intervenant", "Nom", parent=win)
        if label:
            key = "manual_" + uuid.uuid4().hex[:8]
            data["speakers"][key] = {"name": label.strip(), "embeddings": []}
            choices[label + " — " + key] = key
            select["values"] = list(choices)
            name.set(label + " — " + key)
    ttk.Button(form, text="Nouvel intervenant", command=new).pack(anchor="w")
    editor = text_area(form)
    editor.insert("1.0", segment["text"])
    editor.pack(fill="both", expand=True, pady=10)
    include = tk.BooleanVar(value=not segment.get("duplicate_of"))
    if segment.get("duplicate_of"):
        ttk.Checkbutton(form, text="Inclure ce passage dans le compte rendu (écho probable)", variable=include).pack(anchor="w")
    merge = tk.BooleanVar(value=False)
    ttk.Checkbutton(form, text="Réattribuer aussi tous les passages de cette voix (fusion)", variable=merge).pack(anchor="w")
    def save():
        if self.busy and folder == self.active_folder:
            return
        current = read_meeting(folder / "meeting.json")
        key = choices[name.get()]
        current["speakers"].setdefault(key, data["speakers"][key])
        if merge.get() and key != segment["speaker"]:
            redirect_channels(current, segment["speaker"], key)
            for other in current["segments"]:
                if other["speaker"] == segment["speaker"] and other["id"] != segment["id"]:
                    edit_segment(current, other["id"], other["text"], key)
        edit_segment(current, segment["id"], editor.get("1.0", "end-1c"), key)
        if segment.get("duplicate_of") and include.get():
            edited = next(s for s in current["segments"] if s["id"] == segment["id"])
            edited["include_duplicate"] = True
            edited.pop("duplicate_of", None)
        write_json(folder / "meeting.json", current)
        win.destroy()
        self._refresh_selected()
    ttk.Button(form, text="Enregistrer", command=save).pack(anchor="e")
