"""Local meeting documents. Audio is streamed separately; JSON updates are atomic."""
from __future__ import annotations

import json
import logging
import math
import os
import shutil
from datetime import datetime
from pathlib import Path
import uuid
import tempfile
import time

import numpy as np


def user_data_dir() -> Path:
    return Path(os.environ.get("NOVA_DATA_DIR") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Nova")


def write_json(path: Path, data: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name, suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        # Windows readers and antivirus scanners can briefly deny atomic replacement.
        for attempt in range(20):
            try:
                temporary.replace(path)
                break
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(.05)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def read_json(path: Path) -> dict:
    for attempt in range(20):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            break
        except PermissionError:
            # Windows can briefly deny reads while another process replaces a checkpoint.
            if attempt == 19:
                raise
            time.sleep(.05)
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError(f"Format non pris en charge : {path.name}")
    return data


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


def create_meeting(root: Path, title: str = "") -> Path:
    now = datetime.now().astimezone()
    folder = root / (now.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    write_json(folder / "meeting.json", {
        "version": 1, "id": folder.name, "title": title.strip() or "Réunion " + now.strftime("%d/%m/%Y %H:%M"),
        "created_at": now.isoformat(), "state": "recording", "duration": 0,
        "tracks": [], "segments": [], "speakers": {}, "warnings": [],
    })
    return folder


def meetings(root: Path):
    for path in sorted(root.glob("*/meeting.json"), reverse=True):
        try:
            yield path.parent, read_meeting(path)
        except (OSError, ValueError):
            logging.getLogger(__name__).warning("Réunion illisible ignorée : %s", path)


def delete_meeting(folder: Path) -> None:
    manifest = folder / "meeting.json"
    data = read_json(manifest)
    # Keep the history entry until every audio file has actually been removed.
    for path in folder.iterdir():
        if path != manifest:
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()
    manifest.unlink()
    try:
        folder.rmdir()
    except OSError:
        write_json(manifest, data)
        raise


def local_audio(folder: Path, name: str) -> Path:
    path = (folder / name).resolve()
    if path.parent != folder.resolve() or path.suffix != ".wav":
        raise ValueError("Chemin audio invalide")
    return path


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


def normalized(vector) -> np.ndarray:
    array = np.asarray(vector, dtype=np.float32)
    if array.ndim != 1 or not array.size or not np.isfinite(array).all() or np.linalg.norm(array) < 1e-8:
        raise ValueError("Empreinte vocale invalide")
    return array / np.linalg.norm(array)


def match_voice(vector, profiles: dict, model: str, threshold: float = .82, margin: float = .08) -> tuple[str | None, float]:
    query = normalized(vector)
    scores = []
    for key, profile in profiles.items():
        if profile.get("model") != model:
            continue
        try:
            refs = [normalized(v) for v in profile.get("embeddings", [])]
        except ValueError:
            continue
        if not refs or any(ref.shape != query.shape for ref in refs):
            continue
        scores.append((max(float(query @ ref) for ref in refs), key))
    scores.sort(reverse=True)
    if not scores:
        return None, 0.0
    score, key = scores[0]
    runner_up = scores[1][0] if len(scores) > 1 else -1.0
    return (key if score >= threshold and score - runner_up >= margin else None), score


class VoiceProfiles:
    def __init__(self, path: Path | None = None):
        self.path = path or user_data_dir() / "voices.json"

    def load(self) -> dict:
        profiles = read_json(self.path)["profiles"] if self.path.exists() else {}
        if not isinstance(profiles, dict) or any(not isinstance(p, dict) or not isinstance(p.get("name"), str) for p in profiles.values()):
            raise ValueError("Registre des voix invalide")
        return profiles

    def remember(self, name: str, vectors: list, model: str, profile_id: str | None = None) -> str:
        if not name.strip() or not vectors:
            raise ValueError("Un nom et des passages vocaux fiables sont nécessaires.")
        profiles = self.load()
        key = profile_id or uuid.uuid4().hex
        previous = profiles.get(key, {})
        refs = previous.get("embeddings", []) if previous.get("model") == model else []
        profiles[key] = {"name": name.strip(), "model": model,
                         "embeddings": (refs + [normalized(v).tolist() for v in vectors])[-8:]}
        write_json(self.path, {"version": 1, "profiles": profiles})
        return key


def edit_segment(data: dict, segment_id: str, text: str, speaker_id: str) -> None:
    if speaker_id not in data["speakers"]:
        raise ValueError("Intervenant introuvable")
    segment = next(s for s in data["segments"] if s["id"] == segment_id)
    previous_speaker = segment["speaker"]
    segment.setdefault("history", []).append({"text": segment["text"], "speaker": segment["speaker"],
                                              "at": datetime.now().astimezone().isoformat()})
    if text.strip() != segment["text"]:
        segment["done"] = True
    segment["text"], segment["speaker"] = text.strip(), speaker_id
    if previous_speaker != speaker_id:
        from wisper.meeting_models import EMBEDDING_MODEL
        for key in (previous_speaker, speaker_id):
            speaker = data["speakers"][key]
            refs = [normalized(s["embedding"]).tolist() for s in data["segments"]
                    if s["speaker"] == key and s.get("embedding") and not s.get("overlap")
                    and not s.get("duplicate_of") and s["end"] - s["start"] >= 1.5][-8:]
            speaker["embeddings"] = refs
            speaker["model"] = EMBEDDING_MODEL
            if refs:
                speaker["centroid"] = normalized(np.mean(refs, axis=0)).tolist()
            else:
                speaker.pop("centroid", None)
    data["summary_stale"] = True


def enrollment_vectors(data: dict, speaker_id: str) -> list:
    samples = [s for s in data["segments"] if s["speaker"] == speaker_id and s.get("embedding")
               and not s.get("overlap") and not s.get("duplicate_of") and s["end"] - s["start"] >= 1.5][-8:]
    if sum(s["end"] - s["start"] for s in samples) < 3:
        return []
    return [normalized(np.mean([normalized(s["embedding"]) for s in samples], axis=0)).tolist()]
