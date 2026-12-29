import numpy as np

from wisper.meetings.worker.audio.audio_window import audio_window
from wisper.meetings.worker.diarizer.constants import LOOKAHEAD
from wisper.meetings.worker.voices.channel_turns import channel_turns
from wisper.meetings.worker.voices.link_voices import link_voices
from wisper.meetings.worker.voices.recognize import recognize
from wisper.meetings.worker.voices.voice_for import voice_for
from wisper.meetings.worker.voices.voice_print import voice_print


def diarize_chunk(folder, data, chunk, track, diarizer, extractor, profiles):
    origin, source = chunk["start"], track["source"]
    # Past the end of the track, the look-ahead is silence.
    heard = audio_window(folder, track, origin, origin + chunk["duration"] + LOOKAHEAD * .08)
    samples = heard[:round(chunk["duration"] * 16000)]
    turns = []
    if samples.size >= 8000 and np.max(np.abs(samples), initial=0) >= .0001:
        try:
            if diarizer is None:
                raise RuntimeError("Voix indisponibles")
            turns = channel_turns(diarizer.activity(source, heard))
        except Exception:
            warning = "Certains passages sont transcrits sans attribution vocale (diarisation indisponible)."
            if warning not in data["warnings"]:
                data["warnings"].append(warning)
            turns = [{"channel": None, "start": 0, "end": len(samples) / 16000, "overlap": False}]
    for turn in turns:
        start, end = origin + turn["start"], origin + turn["end"]
        speaker, vector, fits = "unknown", None, False
        channels = data.setdefault("channels", {}).setdefault(source, {})
        # A doubtful murmur is transcribed, but adds nobody to the meeting.
        if turn["channel"] is not None and (turn["sure"] or str(turn["channel"]) in channels):
            channel = channels.setdefault(str(turn["channel"]), {"speakers": [], "odd": []})
            vector = voice_print(extractor, samples[int(turn["solo"][0] * 16000):int(turn["solo"][1] * 16000)])
            speaker, fits = voice_for(data, channel, source, start, end, vector)
            if fits:
                recognize(data["speakers"][speaker], profiles)
                speaker = link_voices(data, source, speaker)
        # An extract that does not fit its voice must not serve to remember it.
        data.setdefault("turns", []).append({"source": source, "start": start, "end": end, "speaker": speaker,
                                             "embedding": vector if fits else None, "overlap": turn["overlap"]})
    data.setdefault("diarized_chunks", []).append(chunk["file"])
