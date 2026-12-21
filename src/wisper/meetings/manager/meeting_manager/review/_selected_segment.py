from wisper.meetings.store.read_meeting import read_meeting


def _selected_segment(self):
    if not self.selected or not self.segments.selection():
        raise ValueError("Sélectionner un passage de la transcription.")
    data = read_meeting(self.selected / "meeting.json")
    segment = next(s for s in data["segments"] if s["id"] == self.segments.selection()[0])
    return data, segment
