from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from wisper.meetings.speaker_models.validate_speaker_models import validate_speaker_models
from wisper.meetings.store.read_meeting import read_meeting
from wisper.meetings.voices.voice_profiles.voice_profiles import VoiceProfiles
from wisper.meetings.worker.audio.at_least_half_second import at_least_half_second
from wisper.meetings.worker.audio.audio_window import audio_window
from wisper.meetings.worker.constants import WINDOW
from wisper.meetings.worker.meeting_variant import meeting_variant
from wisper.meetings.worker.passages.add_segment import add_segment
from wisper.meetings.worker.passages.next_window import next_window
from wisper.meetings.worker.passages.ready_until import ready_until
from wisper.meetings.worker.passages.resume_old_meeting import resume_old_meeting
from wisper.meetings.worker.text.commit_point import commit_point
from wisper.meetings.worker.text.sentences import sentences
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
