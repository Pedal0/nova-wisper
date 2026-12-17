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

from wisper.meetings.speaker_models.constants import EMBEDDING_MODEL
from wisper.meetings.speaker_models.validate_speaker_models import validate_speaker_models
from wisper.meetings.voices.voice_profiles.voice_profiles import VoiceProfiles
from wisper.meetings.store.local_audio import local_audio
from wisper.meetings.voices.match_voice import match_voice
from wisper.meetings.voices.normalized import normalized
from wisper.meetings.store.read_meeting import read_meeting
from wisper.shared.files.write_json import write_json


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


def trim_context(previous: str, text: str) -> str:
    old, new = previous.split(), text.split()
    clean = lambda word: re.sub(r"[^\w]", "", word).casefold()
    for count in range(min(12, len(old), len(new)), 1, -1):
        if [clean(w) for w in old[-count:]] == [clean(w) for w in new[:count]]:
            return " ".join(new[count:])
    return text


def at_least_half_second(audio: np.ndarray) -> np.ndarray:
    return np.pad(audio, (0, 8000 - audio.size)) if audio.size < 8000 else audio


def last_sentence(words: list, origin: float) -> tuple[float, str]:
    """(start time, text) of the last sentence of timed words (" word", start, duration) decoded from `origin`.

    The final period of a window cut every 10 s is often a guess: the last sentence is always
    decoded again with the audio that follows, when the same voice carries on.
    """
    ends = [i for i, (word, *_) in enumerate(words[:-1]) if word.rstrip().endswith((".", "?", "!", "…"))]
    first = ends[-1] + 1 if ends else 0
    # From the end of the sentence before (no margin to guess), or from the start of the window.
    return origin + (words[first - 1][1] + words[first - 1][2] if first else 0.0), "".join(w for w, *_ in words[first:]).strip()


def opens_with(words: list, text: str) -> bool:
    """The new decode starts with the sentence it takes over (else nothing moves)."""
    heard, wanted = (re.findall(r"\w+", t.casefold()) for t in ("".join(w for w, *_ in words), text))
    count = min(2, len(wanted))
    return count > 0 and heard[:count] == wanted[:count]


def continues(prior: dict | None, segment: dict) -> bool:
    """The same voice goes on across a 10 s file boundary, or one the diarization lost there ("unknown").

    Text never leaves a named voice for a segment that cannot take that voice (mixed speech).
    A prior corrected by the user since (its text no longer ends with the sentence) stays as it is.
    """
    return (prior is not None and prior.get("tail_start") is not None and abs(prior["end"] - segment["start"]) < .05
            and segment["audio_start"] < .05 and segment["end"] - prior["tail_start"] <= 25
            and prior["text"].endswith(prior["tail_text"])
            and (segment["speaker"] == prior["speaker"] or segment["speaker"] == "unknown"
                 and (prior["speaker"] == "unknown" or not segment.get("overlap"))))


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
    from wisper.engines.assets.cohere_dir import cohere_dir
    from wisper.engines.assets.constants import COHERE_MODELS
    from wisper.engines.assets.validate_model import validate_model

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
            from wisper.engines.parakeet.load_sherpa import load_sherpa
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
        from wisper.engines.create_transcriber import create_transcriber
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
        while not cancel.is_set():
            data = read_meeting(folder / "meeting.json")
            recording = live and data.get("capture_state") == "recording"
            data["state"] = "processing"
            diarized = set(data.get("diarized_chunks", []))
            pending = sorted([(c, t) for t in data["tracks"] for c in t["chunks"] if c["file"] not in diarized],
                             key=lambda pair: pair[0]["start"])
            # A little committed lookahead keeps words at WAV boundaries intact.
            available = [(c, t) for c, t in pending if not recording or
                         (c.get("closed") and data["duration"] >= c["start"] + c["duration"] + .3)]
            if not available and not any(not s.get("done") for s in data["segments"]):
                if not recording:
                    data["segments"].sort(key=lambda s: (s["start"], s["source"]))
                    unchecked = {s["id"] for s in data["segments"] if s["end"] > data.get("processed_until", 0)}
                    flag_echoes(folder, data, {t["source"]: t for t in data["tracks"]}, unchecked)
                    data["processed_until"] = data["duration"]
                    break
                if data.get("progress") != "Transcription à jour · en attente du prochain lot":
                    data["progress"] = "Transcription à jour · en attente du prochain lot"
                    save()
                cancel.wait(.5)
                continue
            for chunk, track in available[:2]:
                if cancel.is_set():
                    break
                data["progress"] = f"Identification des voix : {chunk['start']:.0f}–{chunk['start'] + chunk['duration']:.0f} s"
                save()
                diarize_chunk(folder, data, chunk, track, diarizer, extractor, profiles)
                save()
            tracks = {t["source"]: t for t in data["tracks"]}
            previous = {}
            changed = {s["id"] for s in data["segments"] if s.get("done") and s["end"] > data.get("processed_until", 0)}
            data["segments"].sort(key=lambda s: (s["start"], s["source"]))
            for segment in list(data["segments"]):
                if cancel.is_set():
                    break
                if segment.get("done"):
                    previous[segment["source"]] = segment
                    continue
                if engine is None:
                    data["progress"] = "Chargement de Transcribe " + config.meeting_model
                    save()
                    engine = create_transcriber(cfg, root)
                    if cancel.is_set():
                        break
                data["progress"] = f"Transcription : {segment['start']:.0f}–{segment['end']:.0f} s"
                save()
                prior = previous.get(segment["source"])
                timed = getattr(engine, "transcribe_timed", None)  # None from it: no word times (no torchaudio)
                track = tracks[segment["source"]]
                words = None
                if timed and continues(prior, segment):
                    origin = prior["tail_start"]
                    words = timed(at_least_half_second(audio_window(folder, track, origin, segment["end"])))
                if words and opens_with(words, prior["tail_text"]):
                    # The prior's last sentence moves here, decoded whole with what follows.
                    head = prior["text"][:len(prior["text"]) - len(prior["tail_text"])].strip()
                    if head:
                        prior.update(text=head, end=origin)
                    else:
                        data["segments"].remove(prior)
                    changed.add(prior["id"])
                    if segment["speaker"] == "unknown" and not segment.get("overlap"):
                        segment["speaker"] = prior["speaker"]  # mixed speech is never given a voice
                    segment.update(start=origin, text="".join(w for w, *_ in words).strip())
                else:
                    origin = segment.get("asr_start", segment["start"])
                    audio = at_least_half_second(audio_window(folder, track, origin, segment["end"]))
                    words = timed(audio) if timed else None
                    segment["text"] = "".join(w for w, *_ in words).strip() if words else engine.transcribe(audio)
                    if prior and prior["speaker"] == segment["speaker"] and origin < prior["end"]:
                        segment["text"] = trim_context(prior["text"], segment["text"])
                segment["tail_start"] = None
                if words:
                    tail_start, tail = last_sentence(words, origin)
                    if segment["text"].endswith(tail):
                        segment.update(tail_start=tail_start, tail_text=tail)
                segment["done"] = True
                changed.add(segment["id"])
                previous[segment["source"]] = segment
                save()
            if not cancel.is_set():
                flag_echoes(folder, data, tracks, changed)
                remaining = [c["start"] for c, _ in pending if c["file"] not in data.get("diarized_chunks", [])]
                # A sentence still open at the end of the audio may move into the next batch: its minutes section stays open.
                remaining += [s["tail_start"] for s in previous.values() if s.get("tail_start") is not None]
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
