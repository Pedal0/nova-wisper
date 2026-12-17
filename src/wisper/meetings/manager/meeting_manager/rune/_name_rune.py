from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.voices.voice_profiles.voice_profiles import VoiceProfiles
from wisper.meetings.voices.enrollment_vectors import enrollment_vectors
from wisper.shared.files.write_json import write_json


def _name_rune(self):
    """Name a speaker in Rune, then offer to remember the voice, as the tkinter dialogs do."""
    try:
        data, segment = self._selected_segment()
    except ValueError as exc:
        self._error(exc)
        return
    folder, speaker = self.selected, data["speakers"][segment["speaker"]]
    def finish():
        data["summary_stale"] = True
        write_json(folder / "meeting.json", data)
        self._refresh_selected()
    def remember(answer, name, vectors):
        try:
            if answer.get("ok") is True:
                # A corrected identification must never poison the previously matched profile.
                previous = VoiceProfiles().load().get(speaker.get("profile_id"), {})
                key = speaker.get("profile_id") if previous.get("name") == name else None
                speaker["profile_id"] = VoiceProfiles().remember(name, vectors, EMBEDDING_MODEL, key)
            finish()
        except (ValueError, OSError) as exc:
            self._error(exc)
        return False
    def named(answer):
        name = (answer.get("name") or "").strip()
        if not name:
            return False
        try:
            speaker["name"] = name
            vectors = enrollment_vectors(data, segment["speaker"])
            if vectors:
                self._ask({"kind": "confirm", "title": "Mémoriser la voix", "ok": "Mémoriser",
                           "text": "Reconnaître cette voix lors des prochaines réunions sur ce PC ?"},
                          lambda b: remember(b, name, vectors))
            else:
                finish()
        except (ValueError, OSError) as exc:
            self._error(exc)
        return False
    self._ask({"kind": "name", "title": "Nommer l’intervenant", "text": "Nom pour tous ses passages dans cette réunion",
               "name": speaker["name"]}, named)
