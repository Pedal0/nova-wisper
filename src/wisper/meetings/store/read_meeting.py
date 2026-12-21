import math
from datetime import datetime
from pathlib import Path

from wisper.meetings.store.local_audio import local_audio
from wisper.meetings.store.read_json import read_json


def read_meeting(path: Path) -> dict:
    data = read_json(path)
    capture_path = path.with_name("capture.json")
    if capture_path.exists():
        capture = read_json(capture_path)
        try:
            if capture["state"] not in ("recording", "recorded", "interrupted") or not isinstance(capture["warnings"], list):
                raise ValueError("capture")
            data.update(tracks=capture["tracks"], duration=capture["duration"], capture_state=capture["state"])
            data["warnings"] = list(dict.fromkeys(data["warnings"] + capture["warnings"]))
            if capture["state"] == "recording":
                data["state"] = "recording"
            elif data["state"] == "recording":
                data["state"] = capture["state"]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Document de capture invalide : {capture_path}") from exc
    def number(value):
        return type(value) in (int, float) and math.isfinite(value) and value >= 0
    try:
        if not number(data.get("duration", 0)):
            raise ValueError("duration")
        for name, kind in (("title", str), ("state", str), ("created_at", str), ("tracks", list),
                           ("segments", list), ("speakers", dict), ("warnings", list)):
            if not isinstance(data[name], kind):
                raise ValueError(name)
        datetime.fromisoformat(data["created_at"])
        for track in data["tracks"]:
            if track["source"] not in ("microphone", "system") or not isinstance(track["chunks"], list):
                raise ValueError("track")
            if any(type(track[k]) is not int or track[k] <= 0 for k in ("rate", "channels")):
                raise ValueError("audio format")
            for chunk in track["chunks"]:
                local_audio(path.parent, chunk["file"])
                if not all(number(chunk[k]) for k in ("start", "duration", "frames")):
                    raise ValueError("chunk")
        for speaker in data["speakers"].values():
            if not isinstance(speaker["name"], str):
                raise ValueError("speaker")
        for segment in data["segments"]:
            if not all(isinstance(segment[k], str) for k in ("id", "text", "speaker", "source")):
                raise ValueError("segment")
            if segment["speaker"] not in data["speakers"] or not all(number(segment[k]) for k in ("start", "end")):
                raise ValueError("segment reference")
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"Document de réunion incomplet ou invalide : {path}") from exc
    return data
