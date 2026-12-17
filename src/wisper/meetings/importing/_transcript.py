from wisper.meetings.importing._paragraphs import _paragraphs
from wisper.meetings.importing._read_text import _read_text
from wisper.meetings.importing._subtitles import _subtitles


def _transcript(source, data, cancel):
    text = _read_text(source)
    passages = _subtitles(text, cancel) if source.suffix.lower() in (".vtt", ".srt") else _paragraphs(text, cancel)
    speakers = {}
    for start, end, name, text in passages:
        name = (name or "Intervenant non précisé").strip()
        key = speakers.setdefault(name, "speaker_" + str(len(speakers) + 1))
        data["speakers"].setdefault(key, {"name": name, "embeddings": []})
        data["segments"].append({"id": f"import_{len(data['segments']) + 1:06d}", "source": "transcript",
                                 "speaker": key, "text": text, "done": True, "untimed": start is None,
                                 "start": start or 0, "end": end or 0})
    if not data["segments"]:
        raise ValueError("La transcription ne contient aucun passage de texte.")
    data["duration"] = max(s["end"] for s in data["segments"])
    data.update(state="ready", transcription_state="ready", processed_until=data["duration"],
                progress="Transcription importée · ouvrir Compte rendu puis Générer…")
