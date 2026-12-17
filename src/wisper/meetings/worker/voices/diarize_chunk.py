from types import SimpleNamespace
import uuid

import numpy as np

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.voices.normalized import normalized
from wisper.meetings.worker.audio.audio_window import audio_window
from wisper.meetings.worker.voices.collapse_overlaps import collapse_overlaps
from wisper.meetings.worker.voices.speaker_for import speaker_for


def diarize_chunk(folder, data, chunk, track, diarizer, extractor, profiles):
    origin = max(0, chunk["start"] - .6)
    finish = chunk["start"] + chunk["duration"]
    samples = audio_window(folder, track, origin, finish + .3)
    turns = []
    if samples.size >= 8000 and np.max(np.abs(samples), initial=0) >= .0001:
        try:
            if diarizer is None:
                raise RuntimeError("Voix indisponibles")
            # Sherpa 1.13.2 can crash on an incomplete 10 s window following silence.
            padded = np.pad(samples, (0, (-samples.size) % 160000))
            turns = diarizer.process(padded).sort_by_start_time()
        except Exception:
            warning = "Certains passages sont transcrits sans attribution vocale (diarisation indisponible)."
            if warning not in data["warnings"]:
                data["warnings"].append(warning)
            turns = [SimpleNamespace(start=0, end=len(samples) / 16000, speaker=-1)]
    assigned, vectors = {}, {}
    for turn in sorted(turns, key=lambda t: t.end - t.start, reverse=True):
        overlap = any(t.speaker != turn.speaker and t.start < turn.end and t.end > turn.start for t in turns)
        audio = samples[max(0, int(turn.start * 16000)):int(turn.end * 16000)]
        if extractor is None or overlap or turn.speaker < 0 or audio.size < 1.5 * 16000:
            continue
        try:
            stream = extractor.create_stream()
            stream.accept_waveform(16000, audio)
            stream.input_finished()
            if extractor.is_ready(stream):
                vector = normalized(extractor.compute(stream)).tolist()
                vectors[(turn.start, turn.end)] = vector
                assigned[(turn.start, turn.end)] = speaker_for(vector, data["speakers"], profiles)
        except Exception:
            continue
    for turn in collapse_overlaps(turns):
        start, end = max(chunk["start"], origin + turn.start), min(finish, origin + turn.end)
        if end <= start:
            continue
        embedding = vectors.get((turn.start, turn.end)) if not turn.overlap else None
        speaker = assigned.get((turn.start, turn.end), "unknown") if not turn.overlap else "unknown"
        if speaker == "unknown":
            data["speakers"].setdefault(speaker, {"name": "Voix à identifier", "embeddings": [], "model": EMBEDDING_MODEL})
        # ASR windows never span a detected speaker change.
        for offset in np.arange(start, end, 25):
            segment_end = min(end, float(offset) + 25)
            data["segments"].append({"id": uuid.uuid4().hex, "file": chunk["file"], "source": track["source"],
                "start": float(offset), "end": segment_end,
                "audio_start": float(offset) - chunk["start"], "audio_end": segment_end - chunk["start"],
                "asr_start": max(origin + turn.start, float(offset) - .6),
                "speaker": speaker, "embedding": embedding,
                "overlap": turn.overlap, "text": "", "done": False})
    data.setdefault("diarized_chunks", []).append(chunk["file"])
