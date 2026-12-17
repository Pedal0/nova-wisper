from tkinter import messagebox, simpledialog

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.voices.voice_profiles.voice_profiles import VoiceProfiles
from wisper.meetings.voices.enrollment_vectors import enrollment_vectors
from wisper.shared.files.write_json import write_json


def _name_speaker(self):
    if not self._editable():
        return
    if self.publish:
        self._name_rune()
        return
    try:
        data, segment = self._selected_segment()
        speaker = data["speakers"][segment["speaker"]]
        name = simpledialog.askstring("Nommer l’intervenant", "Nom pour tous ses passages dans cette réunion", initialvalue=speaker["name"], parent=self._parent())
        if not name or not name.strip():
            return
        speaker["name"] = name.strip()
        vectors = enrollment_vectors(data, segment["speaker"])
        if vectors and messagebox.askyesno("Mémoriser la voix", "Reconnaître cette voix lors des prochaines réunions sur ce PC ?", parent=self._parent()):
            # A corrected identification must never poison the previously matched profile.
            previous = VoiceProfiles().load().get(speaker.get("profile_id"), {})
            key = speaker.get("profile_id") if previous.get("name") == name.strip() else None
            speaker["profile_id"] = VoiceProfiles().remember(name, vectors, EMBEDDING_MODEL, key)
        data["summary_stale"] = True
        write_json(self.selected / "meeting.json", data)
        self._refresh_selected()
    except (ValueError, OSError) as exc:
        self._error(exc)
