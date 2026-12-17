from wisper.meetings.store.meetings import meetings
from wisper.meetings.store.read_meeting import read_meeting


def _refresh_list(self):
    if not self.win or not self.win.winfo_exists():
        return
    states = {"recording": "Enregistrement", "processing": "Traitement", "ready": "Prête", "recorded": "À transcrire",
              "interrupted": "Interrompue", "cancelled": "À reprendre", "error": "Erreur"}
    rows = [(folder, data["title"], data["state"]) for folder, data in meetings(self.directory())]
    if self.active_folder and self.active_folder.exists() and all(folder != self.active_folder for folder, _, _ in rows):
        data = read_meeting(self.active_folder / "meeting.json")
        rows.insert(0, (self.active_folder, data["title"], data["state"]))
    current_ids = {folder.name for folder, _, _ in rows}
    for iid in self.list.get_children():
        if iid not in current_ids:
            self.list.delete(iid)
    self._folders = {folder.name: folder for folder, _, _ in rows}
    for folder, title, state in rows:
        values = (title, states.get(state, state))
        if self.list.exists(folder.name):
            self.list.item(folder.name, values=values)
        else:
            self.list.insert("", "end", iid=folder.name, values=values)
