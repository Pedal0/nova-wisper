"""Offline, resumable speaker turns and ASR. Runs in a disposable process."""
from __future__ import annotations

from dataclasses import replace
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


def speaker_for(vector, speakers: dict, profiles: dict) -> str:
    query = normalized(vector)
    candidates = []
    for key, speaker in speakers.items():
        if speaker.get("centroid") and speaker.get("model") == EMBEDDING_MODEL:
            reference = normalized(speaker["centroid"])
            if reference.shape == query.shape:
                candidates.append((float(query @ reference), key))
    candidates.sort(reverse=True)
    if candidates and candidates[0][0] >= .78 and (len(candidates) == 1 or candidates[0][0] - candidates[1][0] >= .05):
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


def run_meeting(folder: Path, root: Path, config, cancel) -> None:
    # A crash must not load an unfinished meeting into the command/injection router.
    data = read_meeting(folder / "meeting.json")
    def save():
        write_json(folder / "meeting.json", data)
    try:
        data["state"] = "processing"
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
        chunks = sorted([(chunk, track) for track in data["tracks"] for chunk in track["chunks"]],
                        key=lambda pair: pair[0]["start"])
        # First diarize all bounded files; release ONNX models before loading the large ASR model.
        for index, (chunk, track) in enumerate(chunks):
            source = track["source"]
            if cancel.is_set():
                break
            if chunk["file"] in data.setdefault("diarized_chunks", []):
                continue
            data["progress"] = f"Voix : piste {index + 1}/{len(chunks)}"
            save()
            origin = max(0, chunk["start"] - .6)
            finish = chunk["start"] + chunk["duration"]
            samples = audio_window(folder, track, origin, finish + .3)
            turns = []
            if samples.size < 8000 or np.max(np.abs(samples), initial=0) < .0001:
                pass
            else:
                try:
                    if diarizer is None:
                        raise RuntimeError("Voix indisponibles")
                    turns = diarizer.process(samples).sort_by_start_time()
                except Exception:
                    warning = "Certains passages sont transcrits sans attribution vocale (diarisation indisponible)."
                    if warning not in data["warnings"]:
                        data["warnings"].append(warning)
                    turns = [SimpleNamespace(start=0, end=len(samples) / 16000, speaker=-1)]
            # Local cluster labels can merge distinct voices; compare each clean turn independently.
            assigned = {}
            vectors = {}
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
                overlap = turn.overlap
                embedding = vectors.get((turn.start, turn.end)) if not overlap else None
                speaker = assigned.get((turn.start, turn.end), "unknown") if not overlap else "unknown"
                if speaker == "unknown":
                    data["speakers"].setdefault(speaker, {"name": "Voix à identifier", "embeddings": [], "model": EMBEDDING_MODEL})
                # ASR windows never span a detected speaker change. Short acknowledgments are padded later.
                for offset in np.arange(start, end, 25):
                    segment_end = min(end, float(offset) + 25)
                    data["segments"].append({"id": uuid.uuid4().hex, "file": chunk["file"], "source": source,
                        "start": float(offset), "end": segment_end,
                        "audio_start": float(offset) - chunk["start"], "audio_end": segment_end - chunk["start"],
                        "asr_start": max(origin + turn.start, float(offset) - .6),
                        "speaker": speaker, "embedding": embedding,
                        "overlap": overlap, "text": "", "done": False})
            data["diarized_chunks"].append(chunk["file"])
            save()
        del diarizer, extractor
        if cancel.is_set():
            data["state"] = "cancelled"
            save()
            return
        from wisper.transcriber import create_transcriber
        cfg = replace(config, backend="cohere", cohere_model=config.meeting_model, cohere_model_dir="",
                      language=config.meeting_language, transcript_mode="verbatim", fallback_to_parakeet=False)
        data["progress"] = "Chargement de Transcribe " + config.meeting_model
        save()
        engine = create_transcriber(cfg, root) if any(not s.get("done") for s in data["segments"]) else None
        tracks = {t["source"]: t for t in data["tracks"]}
        previous = {}
        data["segments"].sort(key=lambda s: (s["start"], s["source"]))
        for index, segment in enumerate(data["segments"]):
            if cancel.is_set():
                break
            if segment.get("done"):
                previous[segment["source"]] = segment
                continue
            data["progress"] = f"Transcription : passage {index + 1}/{len(data['segments'])}"
            save()
            audio = audio_window(folder, tracks[segment["source"]], segment.get("asr_start", segment["start"]), segment["end"])
            if audio.size < 8000:
                audio = np.pad(audio, (0, 8000 - audio.size))
            segment["text"] = engine.transcribe(audio)
            prior = previous.get(segment["source"])
            if prior and prior["speaker"] == segment["speaker"] and segment.get("asr_start", segment["start"]) < prior["end"]:
                segment["text"] = trim_context(prior["text"], segment["text"])
            segment["done"] = True
            previous[segment["source"]] = segment
            save()
        if engine:
            engine.unload()
        # A probable loudspeaker echo stays visible and can be included again during review.
        if not cancel.is_set():
            system = [s for s in data["segments"] if s["source"] == "system" and s["text"]]
            for segment in data["segments"]:
                if segment["source"] != "microphone" or not segment["text"] or segment.get("include_duplicate"):
                    continue
                for other in system:
                    if abs(segment["start"] - other["start"]) > .8 or abs(segment["end"] - other["end"]) > .8:
                        continue
                    first = audio_window(folder, tracks["microphone"], segment["start"], segment["end"])
                    second = audio_window(folder, tracks["system"], other["start"], other["end"])
                    if echo_pair(segment, other, first, second):
                        segment["duplicate_of"] = other["id"]
                        break
        data["state"] = "cancelled" if cancel.is_set() else "ready"
        data["progress"] = "Transcription prête" if data["state"] == "ready" else "Traitement interrompu, reprise possible"
        data["summary_stale"] = True
        save()
    except Exception as exc:
        data["state"] = "error"
        data["error"] = str(exc)
        save()
