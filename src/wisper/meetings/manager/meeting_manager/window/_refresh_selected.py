import time

from wisper.meetings.store.read_json import read_json
from wisper.meetings.store.read_meeting import read_meeting


def _refresh_selected(self):
    if not self.selected or not self.win or not self.win.winfo_exists():
        return
    self.summary.configure(state="disabled" if self.busy and self.selected == self.active_folder else "normal")
    stamp = tuple(path.stat().st_mtime_ns if path.exists() else None for path in
                  (self.selected / name for name in ("meeting.json", "capture.json", "minutes-cache.json")))
    if stamp == self._mtime:
        return
    data = read_meeting(self.selected / "meeting.json")
    self._mtime = stamp
    selected = self.segments.selection()
    ids = {s["id"] for s in data["segments"]}
    for iid in self.segments.get_children():
        if iid not in ids:
            self.segments.delete(iid)
    for index, segment in enumerate(data["segments"]):
        when = "—" if segment.get("untimed") else time.strftime("%H:%M:%S", time.gmtime(segment["start"]))
        tag = {"microphone": "micro", "system": "PC", "transcript": "texte"}.get(segment["source"], segment["source"])
        text = segment["text"] or "…"
        if segment.get("overlap"):
            text = "[voix superposées] " + text
        if segment.get("duplicate_of"):
            text = "[écho probable] " + text
        values = (when + " " + tag, data["speakers"][segment["speaker"]]["name"], text)
        if self.segments.exists(segment["id"]):
            if tuple(self.segments.item(segment["id"], "values")) != values:
                self.segments.item(segment["id"], values=values)
            self.segments.move(segment["id"], "", index)
        else:
            self.segments.insert("", index, iid=segment["id"], values=values)
    if selected and self.segments.exists(selected[0]):
        self.segments.selection_set(selected[0])
    if not self._summary_dirty:
        self.summary.configure(state="normal")
        self.summary.delete("1.0", "end")
        text = data.get("summary_text", "")
        cache_path = self.selected / "minutes-cache.json"
        if not text and cache_path.exists():
            text = read_json(cache_path).get("draft_text", "")
        self.summary.insert("1.0", text)
        self.summary.edit_reset()
        self.summary.edit_modified(False)
        self._summary_dirty = False
        self.summary.configure(state="disabled" if self.busy and self.selected == self.active_folder else "normal")
    if not self.busy:
        self.status.set(data.get("error") or " · ".join(data.get("warnings", [])) or
                        ("Compte rendu à actualiser après correction." if data.get("summary_stale") and data.get("summary_text") else data.get("progress", "Réunion enregistrée")))
