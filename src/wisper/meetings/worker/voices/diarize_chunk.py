from types import SimpleNamespace

import numpy as np

from wisper.meetings.voices.normalized import normalized
from wisper.meetings.worker.audio.audio_window import audio_window
from wisper.meetings.worker.voices.collapse_overlaps import collapse_overlaps
from wisper.meetings.worker.voices.speaker_for import speaker_for


def diarize_chunk(folder, data, chunk, track, diarizer, extractor, profiles):
    # The file alone: a passage is decoded across files, so turns need no context around them, and a 10 s file
    # fills one diarization window exactly (any audio past it would cost a whole second window).
    origin = chunk["start"]
    finish = chunk["start"] + chunk["duration"]
    samples = audio_window(folder, track, origin, finish)
    turns = []
    if samples.size >= 8000 and np.max(np.abs(samples), initial=0) >= .0001:
        try:
            if diarizer is None:
                raise RuntimeError("Voix indisponibles")
            # Sherpa 1.13.2 can crash on an incomplete 10 s window following silence: a shorter last file is padded.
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
        # Mixed speech keeps no voice: a sentence in it is attributed to no one.
        data.setdefault("turns", []).append({"source": track["source"], "start": start, "end": end,
            "speaker": "unknown" if turn.overlap else assigned.get((turn.start, turn.end), "unknown"),
            "embedding": None if turn.overlap else vectors.get((turn.start, turn.end)), "overlap": turn.overlap})
    data.setdefault("diarized_chunks", []).append(chunk["file"])
