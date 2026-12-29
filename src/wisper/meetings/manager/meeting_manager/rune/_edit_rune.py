import uuid

from wisper.meetings.store.edit_segment import edit_segment
from wisper.meetings.store.read_meeting import read_meeting
from wisper.meetings.store.redirect_channels import redirect_channels
from wisper.shared.files.write_json import write_json


def _edit_rune(self, folder, data, segment):
    """Correct or reassign a passage in Rune, saved as the tkinter dialog saves it."""
    def answer(a):
        if a.get("action") != "save" or (self.busy and folder == self.active_folder):
            return False
        try:
            key, new_name = a.get("speaker"), (a.get("new_speaker") or "").strip()
            if new_name:
                key = "manual_" + uuid.uuid4().hex[:8]
                data["speakers"][key] = {"name": new_name, "embeddings": []}
            if key not in data["speakers"]:
                return True
            current = read_meeting(folder / "meeting.json")
            current["speakers"].setdefault(key, data["speakers"][key])
            if a.get("merge") is True and key != segment["speaker"]:
                redirect_channels(current, segment["speaker"], key)
                for other in current["segments"]:
                    if other["speaker"] == segment["speaker"] and other["id"] != segment["id"]:
                        edit_segment(current, other["id"], other["text"], key)
            edit_segment(current, segment["id"], a.get("text", segment["text"]), key)
            if segment.get("duplicate_of") and a.get("include") is True:
                edited = next(s for s in current["segments"] if s["id"] == segment["id"])
                edited["include_duplicate"] = True
                edited.pop("duplicate_of", None)
            write_json(folder / "meeting.json", current)
            self._refresh_selected()
        except (ValueError, OSError) as exc:
            self._error(exc)
        return False
    speakers = [{"key": key, "label": value["name"] + " — " + key} for key, value in data["speakers"].items()]
    self._ask({"kind": "edit", "title": "Corriger le passage", "text": segment["text"], "speakers": speakers,
               "speaker": segment["speaker"], "duplicate": bool(segment.get("duplicate_of"))}, answer)
