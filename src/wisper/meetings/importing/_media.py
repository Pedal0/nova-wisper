import shutil
import time

from wisper.meetings.capture.track_writer.track_writer import TrackWriter
from wisper.meetings.importing._check_cancel import _check_cancel


def _media(source, folder, data, cancel, progress):
    try:
        import av
    except ImportError as exc:
        raise RuntimeError("Le décodeur audio/vidéo manque. Installer les dépendances meetings (PyAV).") from exc
    track = {"source": "system", "device": "Fichier importé", "rate": 16000, "channels": 1, "chunks": []}
    data["tracks"] = [track]
    def check_space():
        if shutil.disk_usage(folder).free < 64 * 1024**2:
            raise OSError("Espace disque insuffisant pour importer la réunion.")
    # Staging is unpublished: save its manifest once, after the entire import succeeds.
    writer = TrackWriter(folder, track, check_space)
    frames, reported = 0, 0.0
    def append(frame):
        nonlocal frames, reported
        _check_cancel(cancel)
        pcm = frame.to_ndarray().astype("<i2", copy=False).tobytes()
        writer.append(pcm, frames / 16000)
        frames += len(pcm) // 2
        if time.monotonic() - reported >= .25:
            reported = time.monotonic()
            progress(f"Import audio · {frames / 16000:.0f} s décodées")
    try:
        with av.open(str(source), options={"protocol_whitelist": "file"}) as container:
            if not container.streams.audio:
                raise ValueError("Ce fichier ne contient aucune piste audio.")
            stream = container.streams.audio[0]
            stream.codec_context.thread_count = 1
            duration = float(stream.duration * stream.time_base) if stream.duration is not None else (container.duration or 0) / av.time_base
            if shutil.disk_usage(folder).free < duration * 32000 + 128 * 1024**2:
                raise OSError("Espace disque insuffisant pour l’audio décodé de cette réunion.")
            resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
            for frame in container.decode(stream):
                _check_cancel(cancel)
                for converted in resampler.resample(frame):
                    append(converted)
            for converted in resampler.resample(None):
                append(converted)
    finally:
        writer.close()
    if not frames:
        raise ValueError("La piste audio est vide.")
    data.update(state="recorded", duration=frames / 16000, progress="Audio importé · préparation de la transcription locale")
