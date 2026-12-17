from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from wisper.meetings.speaker_models.validate_speaker_models import validate_speaker_models
from wisper.meetings.store.read_meeting import read_meeting
from wisper.meetings.voices.voice_profiles.voice_profiles import VoiceProfiles
from wisper.meetings.worker.audio.at_least_half_second import at_least_half_second
from wisper.meetings.worker.audio.audio_window import audio_window
from wisper.meetings.worker.meeting_variant import meeting_variant
from wisper.meetings.worker.text.continues import continues
from wisper.meetings.worker.text.last_sentence import last_sentence
from wisper.meetings.worker.text.opens_with import opens_with
from wisper.meetings.worker.text.trim_context import trim_context
from wisper.meetings.worker.voices.diarize_chunk import diarize_chunk
from wisper.meetings.worker.voices.flag_echoes import flag_echoes
from wisper.shared.files.write_json import write_json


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
