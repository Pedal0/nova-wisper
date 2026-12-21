from wisper.meetings.store.read_meeting import read_meeting
from wisper.shared.files.write_json import write_json


def _save_summary(self):
    if not self.selected or not self._summary_dirty:
        return
    if self.busy and self.selected == self.active_folder:
        return
    data = read_meeting(self.selected / "meeting.json")
    data["summary_text"] = self.summary.get("1.0", "end-1c")
    write_json(self.selected / "meeting.json", data)
    self._summary_dirty = False
