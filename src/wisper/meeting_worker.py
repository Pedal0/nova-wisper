"""Incremental, resumable speaker turns and ASR in a disposable process."""
from __future__ import annotations

from dataclasses import replace
from bisect import bisect_left, bisect_right
from pathlib import Path
import uuid
import wave
import re
from types import SimpleNamespace

import numpy as np

from wisper.meeting_models import EMBEDDING_MODEL, validate_speaker_models
from wisper.meeting_store import VoiceProfiles, local_audio, match_voice, normalized, read_meeting, write_json


def read_audio(path: Path, start: float = 0, end: float | None = None) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wav:
        if wav.getsampwidth() != 2:
            raise ValueError("Audio PCM16 requis")
        rate = wav.getframerate()
        first = min(wav.getnframes(), max(0, round(start * rate)))
        last = wav.getnframes() if end is None else min(wav.getnframes(), max(first, round(end * rate)))
        wav.setpos(first)
        pcm = np.frombuffer(wav.readframes(last - first), dtype="<i2")
        samples = pcm.reshape(-1, wav.getnchannels()).mean(axis=1, dtype=np.float32)
        samples *= 1 / 32768
        return samples, rate


def audio16(path: Path, start: float = 0, end: float | None = None) -> np.ndarray:
    samples, rate = read_audio(path, start, end)
    if rate != 16000:
        from scipy.signal import resample_poly
        from math import gcd
        factor = gcd(rate, 16000)
        samples = resample_poly(samples, 16000 // factor, rate // factor)
    return np.ascontiguousarray(samples, dtype=np.float32)


# A voice heard through a call or a room microphone scores only about 0.6-0.8 against itself.
SAME_VOICE = .65
# Below this, the voice is clearly someone else. In between, or when two speakers tie, the turn
# stays unattributed: a new speaker there would split one voice in two, and every later turn of
# that voice would then tie between its copies and spawn yet another one.
NEW_VOICE = .5
TIE_MARGIN = .05


def speaker_for(vector, speakers: dict, profiles: dict) -> str:
    query = normalized(vector)
    candidates = []
    for key, speaker in speakers.items():
        if speaker.get("centroid") and speaker.get("model") == EMBEDDING_MODEL:
            reference = normalized(speaker["centroid"])
            if reference.shape == query.shape:
                candidates.append((float(query @ reference), key))
    candidates.sort(reverse=True)
    if candidates and candidates[0][0] >= NEW_VOICE:
        if candidates[0][0] < SAME_VOICE or len(candidates) > 1 and candidates[0][0] - candidates[1][0] < TIE_MARGIN:
            return "unknown"
        key = candidates[0][1]
        refs = speakers[key].setdefault("embeddings", [])
        refs.append(query.tolist())
        del refs[:-8]
        speakers[key]["centroid"] = normalized(np.mean(refs, axis=0)).tolist()
        return key
    key = "speaker_" + uuid.uuid4().hex[:8]
    profile_id, score = match_voice(query, profiles, EMBEDDING_MODEL)
    speakers[key] = {"name": profiles[profile_id]["name"] if profile_id else f"Intervenant {len(speakers) + 1}",
                     "profile_id": profile_id, "match_score": score, "centroid": query.tolist(),
                     "embeddings": [query.tolist()], "model": EMBEDDING_MODEL}
    return key


def audio_window(folder: Path, track: dict, start: float, end: float) -> np.ndarray:
    """Read bounded context across PCM chunks; clock gaps remain silence."""
    result = np.zeros(max(0, round((end - start) * 16000)), dtype=np.float32)
    for chunk in track["chunks"]:
        lo, hi = max(start, chunk["start"]), min(end, chunk["start"] + chunk["duration"])
        if hi <= lo:
            continue
        samples = audio16(local_audio(folder, chunk["file"]), lo - chunk["start"], hi - chunk["start"])
        destination = round((lo - start) * 16000)
        count = min(round((hi - lo) * 16000), samples.size, result.size - destination)
        if count > 0:
            result[destination:destination + count] = samples[:count]
    return result


def at_least_half_second(audio: np.ndarray) -> np.ndarray:
    return np.pad(audio, (0, 8000 - audio.size)) if audio.size < 8000 else audio


_SENTENCE_END = (".", "?", "!", "…")
WINDOW = 25.0  # longest passage decoded at once
PAUSE = 2.0  # silence that closes a passage: its last sentence is then complete


def ready_until(track: dict, diarized: set) -> float:
    """End of the track's audio whose speaker turns are known, from its start."""
    end = 0.0
    for chunk in sorted(track["chunks"], key=lambda c: c["start"]):
        if chunk["file"] not in diarized:
            break
        end = chunk["start"] + chunk["duration"]
    return end


def next_window(turns: list, cursor: float, ready: float, final: bool):
    """(start, end, closed) of the next passage after `cursor`, or None when only silence is left.

    Only speech found by the diarization is decoded (a microphone track is mostly silence), but a passage
    runs on through pauses shorter than PAUSE, whoever speaks: no word between two turns is lost.
    closed: the passage ends in a long pause or the end of the audio, so its last sentence is complete.
    """
    later = [t for t in turns if t["end"] > cursor]
    if not later:
        return None
    start, run_end, closed = max(cursor, later[0]["start"] - .3), later[0]["end"], final
    for turn in later[1:]:
        if turn["start"] - run_end >= PAUSE:
            closed = True
            break
        run_end = max(run_end, turn["end"])
    closed = closed or ready - run_end >= PAUSE
    end = min(run_end + .3, ready) if closed else ready
    return (start, start + WINDOW, False) if end - start > WINDOW else (start, end, closed)


def commit_point(words: list, length: float, closed: bool):
    """(word count, seconds) to commit from a passage decoded with word times; seconds None: wait for more audio.

    As in dictation, the open sentence at the end is decoded again with the audio that follows,
    unless the passage is closed. A full window without a sentence end is cut at its widest pause.
    """
    full = length >= WINDOW - .01
    ends = [i for i, (word, *_) in enumerate(words[:-1]) if word.rstrip().endswith(_SENTENCE_END)]
    if closed or not ends and full and len(words) < 2:
        return len(words), length
    if ends:
        i = ends[-1]
    elif not full:
        return 0, None
    else:
        i = max(range(len(words) - 1), key=lambda i: words[i + 1][1] - words[i][1] - words[i][2])
    return i + 1, (words[i][1] + words[i][2] + words[i + 1][1]) / 2


def sentences(words: list) -> list:
    groups = [[]]
    for word in words:
        groups[-1].append(word)
        if word[0].rstrip().endswith(_SENTENCE_END):
            groups.append([])
    return [group for group in groups if group]


def turn_for(turns: list, start: float, end: float):
    """The turn covering most of [start, end], else one less than a second away (overlap < 0 is a distance)."""
    reach = lambda turn: min(end, turn["end"]) - max(start, turn["start"])
    best = max(turns, key=reach, default=None)
    return best if best is not None and reach(best) > -1 else None


def add_segment(data: dict, track: dict, turns: list, start: float, end: float, text: str) -> set:
    """One transcribed passage, given the voice of the turn it falls in. Returns its id, or nothing when empty."""
    if not text:
        return set()
    turn = turn_for(turns, start, end)
    speaker = turn["speaker"] if turn else "unknown"
    if speaker == "unknown":
        data["speakers"].setdefault(speaker, {"name": "Voix à identifier", "embeddings": [], "model": EMBEDDING_MODEL})
    chunk = next((c for c in reversed(track["chunks"]) if c["start"] <= start), track["chunks"][0])
    segment = {"id": uuid.uuid4().hex, "file": chunk["file"], "source": track["source"], "start": start, "end": end,
               "speaker": speaker, "embedding": turn["embedding"] if turn else None,
               "overlap": bool(turn and turn["overlap"]), "text": text, "done": True}
    data["segments"].append(segment)
    return {segment["id"]}


def resume_old_meeting(data: dict) -> None:
    """A meeting begun before continuous transcription carries on after its last transcribed passage.

    Its untranscribed placeholders go, and their audio is diarized again into speaker turns.
    """
    if "asr_until" in data:
        return
    data["asr_until"], data["turns"] = {}, []
    for track in data["tracks"]:
        own = [s for s in data["segments"] if s.get("source") == track["source"]]
        waiting = [s["start"] for s in own if not s.get("done") and not s.get("text")]
        # From the first untranscribed passage: a passage corrected by hand after it may then appear twice, none is lost.
        cursor = min(waiting) if waiting else max((s["end"] for s in own if s.get("done")), default=0.0)
        data["asr_until"][track["source"]] = cursor
        if waiting:  # a finished meeting is left as it is: all its speech was already in passages
            late = {c["file"] for c in track["chunks"] if c["start"] + c["duration"] > cursor}
            data["diarized_chunks"] = [f for f in data.get("diarized_chunks", []) if f not in late]
    data["segments"] = [s for s in data["segments"] if s.get("done", True) or s.get("text")]


def collapse_overlaps(turns):
    """Keep mixed speech once, explicitly unassigned, rather than transcribing it twice."""
    regions = []
    for turn in sorted(turns, key=lambda t: t.start):
        if regions and turn.start < regions[-1].end:
            last = regions[-1]
            last.end = max(last.end, turn.end)
            last.overlap = last.overlap or last.speaker != turn.speaker
            if last.overlap:
                last.speaker = -1
        else:
            regions.append(SimpleNamespace(start=turn.start, end=turn.end, speaker=turn.speaker, overlap=False))
    return regions


def echo_pair(a: dict, b: dict, first: np.ndarray, second: np.ndarray) -> bool:
    """Only flag coincident, matching speech with strong waveform correlation."""
    from scipy.signal import correlate
    if a["source"] == b["source"] or a.get("overlap") or b.get("overlap"):
        return False
    words = lambda text: re.findall(r"\w+", text.casefold())
    if len(words(a["text"])) < 3 or words(a["text"]) != words(b["text"]):
        return False
    size = min(first.size, second.size, 8 * 16000)
    if size < 16000:
        return False
    x, y = first[:size:4], second[:size:4]
    x, y = x - x.mean(), y - y.mean()
    norm = float(np.linalg.norm(x) * np.linalg.norm(y))
    if norm < 1e-8:
        return False
    scores = correlate(x, y, mode="full", method="fft")
    middle = len(x) - 1
    return float(np.max(np.abs(scores[max(0, middle - 2000):middle + 2001]))) / norm >= .7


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


def flag_echoes(folder, data, tracks, changed):
    system = [s for s in data["segments"] if s["source"] == "system" and s["text"]]
    starts = [s["start"] for s in system]
    for segment in data["segments"]:
        if segment["source"] != "microphone" or not segment["text"] or segment.get("include_duplicate"):
            continue
        for other in system[bisect_left(starts, segment["start"] - .8):bisect_right(starts, segment["start"] + .8)]:
            if not ({segment["id"], other["id"]} & changed) or abs(segment["end"] - other["end"]) > .8:
                continue
            first = audio_window(folder, tracks["microphone"], segment["start"], segment["end"])
            second = audio_window(folder, tracks["system"], other["start"], other["end"])
            if echo_pair(segment, other, first, second):
                segment["duplicate_of"] = other["id"]
                break


def meeting_variant(root: Path, wanted: str) -> tuple[str, str | None]:
    """The Transcribe variant to load and a warning when the wanted one is missing but another is installed."""
    from wisper.model_assets import COHERE_MODELS, cohere_dir, validate_model

    def installed(variant):
        try:
            validate_model(root / cohere_dir(variant), "cohere", variant)
            return True
        except FileNotFoundError:
            return False

    if installed(wanted):
        return wanted, None
    other = next((v for v in COHERE_MODELS if v != wanted and installed(v)), None)
    if other is None:
        return wanted, None  # the load error then names the missing download
    return other, f"Transcribe {wanted} non installé : Transcribe {other} utilisé."


def run_meeting(folder: Path, root: Path, config, cancel, live: bool = False) -> None:
    # A crash must not load an unfinished meeting into the command/injection router.
    data = read_meeting(folder / "meeting.json")
    engine = None
    def save():
        write_json(folder / "meeting.json", data)
    try:
        data["state"] = "processing"
        data["transcription_state"] = "processing"
        data.pop("error", None)
        data["progress"] = "Préparation des voix"
        save()
        diarizer = extractor = None
        try:
            directory = validate_speaker_models(root)
            from wisper.transcriber import load_sherpa
            sherpa = load_sherpa()
            diarization_config = sherpa.OfflineSpeakerDiarizationConfig(
                segmentation=sherpa.OfflineSpeakerSegmentationModelConfig(
                    pyannote=sherpa.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(directory / "segmentation.onnx")),
                    num_threads=config.num_threads, provider="cpu"),
                embedding=sherpa.SpeakerEmbeddingExtractorConfig(model=str(directory / "embedding.onnx"), num_threads=config.num_threads),
                clustering=sherpa.FastClusteringConfig(num_clusters=-1, threshold=.3),
                min_duration_on=.2, min_duration_off=.3,
            )
            diarizer = sherpa.OfflineSpeakerDiarization(diarization_config)
            extractor = sherpa.SpeakerEmbeddingExtractor(diarization_config.embedding)
        except Exception as exc:
            data["warnings"].append(f"Identification vocale indisponible : {exc}. Transcription sans attribution.")
        try:
            profiles = VoiceProfiles().load()
        except (OSError, ValueError, KeyError):
            profiles = {}
            data["warnings"].append("Profils vocaux illisibles ; identification limitée à cette réunion.")
        from wisper.transcriber import create_transcriber
        variant, warning = meeting_variant(root, config.meeting_model)
        if warning and warning not in data["warnings"]:
            data["warnings"].append(warning)
        config = replace(config, meeting_model=variant)
        cfg = replace(config, backend="cohere", cohere_model=variant, cohere_model_dir="",
                      language=config.meeting_language, transcript_mode="verbatim", fallback_to_parakeet=False)
        save()
        if live and not cancel.is_set():
            data["progress"] = "Chargement de Transcribe " + config.meeting_model
            save()
            engine = create_transcriber(cfg, root)
        waiting = {}  # source -> (cursor, ready, final) of an open sentence: decoded again only once more audio is ready
        while not cancel.is_set():
            data = read_meeting(folder / "meeting.json")
            resume_old_meeting(data)
            recording = live and data.get("capture_state") == "recording"
            data["state"] = "processing"
            diarized = set(data.get("diarized_chunks", []))
            pending = sorted([(c, t) for t in data["tracks"] for c in t["chunks"] if c["file"] not in diarized],
                             key=lambda pair: pair[0]["start"])
            # A little committed lookahead keeps words at WAV boundaries intact.
            available = [(c, t) for c, t in pending if not recording or
                         (c.get("closed") and data["duration"] >= c["start"] + c["duration"] + .3)]
            for chunk, track in available[:2]:
                if cancel.is_set():
                    break
                data["progress"] = f"Identification des voix : {chunk['start']:.0f}–{chunk['start'] + chunk['duration']:.0f} s"
                save()
                diarize_chunk(folder, data, chunk, track, diarizer, extractor, profiles)
                save()
            tracks = {t["source"]: t for t in data["tracks"]}
            cursors, diarized, changed = data["asr_until"], set(data.get("diarized_chunks", [])), set()
            # Each track is transcribed on, like dictation: cut only at a sentence end, the open sentence decoded again.
            for source, track in tracks.items():
                turns = sorted((t for t in data.get("turns", []) if t["source"] == source), key=lambda t: t["start"])
                ready = ready_until(track, diarized)
                final = not recording and all(c["file"] in diarized for c in track["chunks"])
                while not cancel.is_set():
                    cursor = cursors.get(source, 0.0)
                    window = next_window(turns, cursor, ready, final)
                    if window is None:
                        # Silence up to `ready`; half a second stays open for a word the next turn starts with.
                        cursors[source] = max(cursor, ready if final else ready - .5)
                        break
                    if waiting.get(source) == (cursor, ready, final):
                        break
                    start, end, closed = window
                    if engine is None:
                        data["progress"] = "Chargement de Transcribe " + config.meeting_model
                        save()
                        engine = create_transcriber(cfg, root)
                        if cancel.is_set():
                            break
                    data["progress"] = f"Transcription : {start:.0f}–{end:.0f} s"
                    save()
                    audio = at_least_half_second(audio_window(folder, track, start, end))
                    timed = getattr(engine, "transcribe_timed", None)  # None from it: no word times (no torchaudio)
                    words = timed(audio) if timed else None
                    full = end - start >= WINDOW - .01
                    if words is None and not (closed or full):
                        waiting[source] = (cursor, ready, final)  # without word times, a passage is kept whole
                        break
                    if words is None:
                        cut = end - start
                        changed |= add_segment(data, track, turns, start, end, engine.transcribe(audio).strip())
                    else:
                        count, cut = commit_point(words, end - start, closed)
                        if cut is None:
                            waiting[source] = (cursor, ready, final)
                            break
                        for group in sentences(words[:count]):
                            changed |= add_segment(data, track, turns, start + group[0][1], start + group[-1][1] + group[-1][2],
                                                   "".join(w for w, *_ in group).strip())
                    cursors[source] = start + cut
                    save()
                    if not (closed or full):
                        # The open sentence left needs the audio that follows: decoding it alone now adds nothing.
                        waiting[source] = (cursors[source], ready, final)
                        break
            data["turns"] = [t for t in data.get("turns", []) if t["end"] > cursors.get(t["source"], 0.0)]
            if cancel.is_set():
                break
            if not available and not changed:
                if not recording:
                    data["segments"].sort(key=lambda s: (s["start"], s["source"]))
                    unchecked = {s["id"] for s in data["segments"] if s["end"] > data.get("processed_until", 0)}
                    flag_echoes(folder, data, tracks, unchecked)
                    data["processed_until"] = data["duration"]
                    break
                if data.get("progress") != "Transcription à jour · en attente du prochain lot":
                    data["progress"] = "Transcription à jour · en attente du prochain lot"
                    save()
                cancel.wait(.5)
                continue
            data["segments"].sort(key=lambda s: (s["start"], s["source"]))
            flag_echoes(folder, data, tracks, changed)
            remaining = [c["start"] for t in data["tracks"] for c in t["chunks"] if c["file"] not in diarized]
            # An open sentence holds its track back: its minutes section stays open until it is complete.
            remaining += [cursors.get(t["source"], 0.0) for t in data["tracks"] if t["chunks"]]
            data["processed_until"] = min(remaining, default=data["duration"])
            data["summary_stale"] = True
            save()
        data["state"] = "cancelled" if cancel.is_set() else "ready"
        data["transcription_state"] = data["state"]
        data["progress"] = "Transcription prête" if data["state"] == "ready" else "Traitement interrompu, reprise possible"
        data["summary_stale"] = True
        save()
    except Exception as exc:
        data["state"] = "error"
        data["transcription_state"] = "error"
        data["error"] = str(exc)
        save()
    finally:
        if engine:
            engine.unload()
