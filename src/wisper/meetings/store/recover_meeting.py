from pathlib import Path

from wisper.meetings.store.local_audio import local_audio
from wisper.meetings.store.read_meeting import read_meeting
from wisper.shared.files.write_json import write_json


def recover_meeting(folder: Path) -> dict:
    """Recover closed WAV headers, including the last file of an interrupted writer."""
    import wave
    data = read_meeting(folder / "meeting.json")
    if data["state"] not in ("recording", "processing", "stopping"):
        return data
    for track in data["tracks"]:
        valid = []
        for chunk in track["chunks"]:
            try:
                with wave.open(str(local_audio(folder, chunk["file"])), "rb") as wav:
                    available = min(wav.getnframes(), max(0, local_audio(folder, chunk["file"]).stat().st_size - 44) // (2 * wav.getnchannels()))
                    chunk["frames"] = available
                    chunk["duration"] = available / wav.getframerate()
                    chunk["closed"] = True
                if available:
                    valid.append(chunk)
            except (OSError, EOFError, wave.Error):
                data["warnings"].append("Fichier audio incomplet : " + chunk["file"])
        track["chunks"] = valid
    data["state"] = "interrupted"
    data["warnings"].append("Session interrompue. Les passages enregistrés sont conservés.")
    data["duration"] = max((c["start"] + c["duration"] for t in data["tracks"] for c in t["chunks"]), default=0)
    if (folder / "capture.json").exists():
        data["capture_state"] = "interrupted"
        write_json(folder / "capture.json", {"version": 1, **{
            key: data[key] for key in ("state", "duration", "tracks", "warnings")}})
    write_json(folder / "meeting.json", data)
    return data
