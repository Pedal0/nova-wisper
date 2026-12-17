from wisper.meetings.store.read_meeting import read_meeting


def _resume(self):
    if self.busy or self.probe or not self.selected:
        return
    data = read_meeting(self.selected / "meeting.json")
    if data.get("imported_from") and not data["tracks"]:
        self.book.select(1)
        self.status.set("La transcription importée est prête. Cliquer Générer… dans Compte rendu.")
        return
    self._launch(self.selected)
