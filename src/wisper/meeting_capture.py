"""Two WASAPI input streams, a bounded callback queue, and a single disk writer."""
from __future__ import annotations

import queue
import shutil
import threading
import time
import wave
from pathlib import Path

import numpy as np

from wisper.meeting_store import read_meeting
from wisper.shared.files.write_json import write_json


def devices() -> tuple[list[dict], list[dict]]:
    import pyaudiowpatch as pa
    with pa.PyAudio() as audio:
        host = audio.get_host_api_info_by_type(pa.paWASAPI)
        entries = [d for d in audio.get_device_info_generator() if d["hostApi"] == host["index"]]
        return ([d for d in entries if d["maxInputChannels"] and not d["isLoopbackDevice"]],
                [d for d in entries if d["maxOutputChannels"]])


class TrackWriter:
    def __init__(self, folder: Path, track: dict, save, seconds: float = 10):
        self.folder, self.track, self.save = folder, track, save
        self.limit = int(seconds * track["rate"])
        self.wav = self.file = None
        self.chunk = None

    def append(self, pcm: bytes, start: float) -> None:
        width = self.track["channels"] * 2
        if len(pcm) % width:
            raise ValueError("Trame PCM incomplète")
        if self.chunk and abs(start - (self.chunk["start"] + self.chunk["frames"] / self.track["rate"])) > .25:
            self.close()  # Preserve clock discontinuities as separate time ranges.
        while pcm:
            if self.wav is None:
                name = f'{self.track["source"]}-{len(self.track["chunks"]):05d}.wav'
                self.chunk = {"file": name, "start": max(0, start), "frames": 0, "duration": 0, "closed": False}
                self.track["chunks"].append(self.chunk)
                self.file = (self.folder / name).open("wb")
                self.wav = wave.open(self.file, "wb")
                self.wav.setparams((self.track["channels"], 2, self.track["rate"], 0, "NONE", "not compressed"))
                self.save()
            frames = min(len(pcm) // width, self.limit - self.chunk["frames"])
            part, pcm = pcm[:frames * width], pcm[frames * width:]
            self.wav.writeframes(part)
            self.file.flush()  # Header is current, including in the active chunk.
            self.chunk["frames"] += frames
            self.chunk["duration"] = self.chunk["frames"] / self.track["rate"]
            start += frames / self.track["rate"]
            if self.chunk["frames"] >= self.limit:
                self.close()

    def close(self) -> None:
        if self.wav:
            self.wav.close()
            self.file.close()
            self.chunk["closed"] = True
            self.wav = self.file = None
            self.chunk = None
            self.save()


class MeetingRecorder:
    def __init__(self, folder: Path | None, microphone: str = "", output: str = ""):
        self.folder, self.microphone, self.output = folder, microphone, output
        self.levels = {"microphone": 0.0, "system": 0.0}
        self.error = ""
        self.free_bytes = 0
        self.started = 0.0
        self.active = False
        self._audio = None
        self._streams = []
        self._queue = queue.Queue(maxsize=256)
        self._stop = threading.Event()
        self._writer = None
        self._writers = {}
        self._data = None
        self._stop_lock = threading.Lock()
        self._finished = False
        self._last_frame = {"microphone": 0.0, "system": 0.0}

    def _save(self):
        if self.folder:
            if self._data is None:
                return
            if self._data["state"] == "recording":
                self._data["duration"] = max(0, time.perf_counter() - self.started)
            # Capture and inference each own a document: neither can overwrite the other's checkpoints.
            write_json(self.folder / "capture.json", {"version": 1, **{
                key: self._data[key] for key in ("state", "duration", "tracks", "warnings")}})

    def start(self) -> None:
        import pyaudiowpatch as pa
        self._audio = pa.PyAudio()
        try:
            host = self._audio.get_host_api_info_by_type(pa.paWASAPI)
            entries = [d for d in self._audio.get_device_info_generator() if d["hostApi"] == host["index"]]
            def select(name, default, is_input):
                candidates = [d for d in entries if d["maxInputChannels" if is_input else "maxOutputChannels"] and not d["isLoopbackDevice"]]
                selected = next((d for d in candidates if d["name"] == name), None) if name else next((d for d in candidates if d["index"] == default), None)
                if selected is None:
                    raise RuntimeError("Périphérique audio indisponible : " + (name or "défaut Windows"))
                return selected
            mic = select(self.microphone, host["defaultInputDevice"], True)
            out = select(self.output, host["defaultOutputDevice"], False)
            loop = self._audio.get_wasapi_loopback_analogue_by_dict(out)
            if self.folder:
                self.free_bytes = shutil.disk_usage(self.folder).free
                if self.free_bytes < 256 * 1024**2:
                    raise RuntimeError("Moins de 256 Mo disponibles pour l’enregistrement.")
                self._data = read_meeting(self.folder / "meeting.json")
            self.started = time.perf_counter()
            for source, device in (("microphone", mic), ("system", loop)):
                rate, channels = int(device["defaultSampleRate"]), int(device["maxInputChannels"])
                track = {"source": source, "device": device["name"], "rate": rate, "channels": channels, "chunks": []}
                if self.folder:
                    self._data["tracks"].append(track)
                    self._writers[source] = TrackWriter(self.folder, track, self._save)
                def callback(pcm, count, info, status, source=source, rate=rate):
                    if self._stop.is_set():
                        return None, pa.paComplete
                    samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
                    self._last_frame[source] = time.perf_counter()
                    self.levels[source] = float(np.sqrt(np.mean(samples**2))) if samples.size else 0
                    # PortAudio clocks are per stream; translate ADC age to the common monotonic clock.
                    age = info["current_time"] - info["input_buffer_adc_time"]
                    if not 0 <= age < 5:
                        age = count / rate
                    timestamp = time.perf_counter() - self.started - age
                    if status:
                        self.error = "Discontinuité audio détectée. Enregistrement arrêté ; les pistes sont conservées."
                        self._stop.set()
                        return None, pa.paAbort
                    if self.folder:
                        try:
                            self._queue.put_nowait((source, pcm, timestamp))
                        except queue.Full:
                            self.error = "Le disque ne suit pas la capture audio. Les pistes enregistrées sont conservées."
                            self._stop.set()
                            return None, pa.paAbort
                    return None, pa.paContinue
                self._streams.append(self._audio.open(format=pa.paInt16, channels=channels, rate=rate,
                    input=True, input_device_index=device["index"], frames_per_buffer=2048,
                    stream_callback=callback, start=False))
            self._save()
            if self.folder:
                self._writer = threading.Thread(target=self._write_loop, daemon=True)
                self._writer.start()
            self.active = True
            for stream in self._streams:
                stream.start_stream()
        except Exception as exc:
            self.error = f"Démarrage audio impossible : {exc}"
            self.stop()
            raise

    def _write_loop(self):
        checked = time.monotonic()
        try:
            while not self._stop.is_set() or not self._queue.empty():
                try:
                    source, pcm, start = self._queue.get(timeout=.2)
                except queue.Empty:
                    continue
                self._writers[source].append(pcm, start)
                if time.monotonic() - checked > 2:
                    checked = time.monotonic()
                    self.free_bytes = shutil.disk_usage(self.folder).free
                    if self.free_bytes < 64 * 1024**2:
                        raise OSError("Espace disque insuffisant")
                    self._save()
        except Exception as exc:
            self.error = f"Capture arrêtée : {exc}"
            self._stop.set()
        finally:
            for writer in self._writers.values():
                try:
                    writer.close()
                except OSError:
                    self.error = "Impossible de finaliser le disque. Les fichiers audio sont récupérables."

    def stop(self) -> None:
        with self._stop_lock:
            if not self._finished:
                self._finish()
                self._finished = True

    def _finish(self) -> None:
        for stream in self._streams:
            try:
                stream.stop_stream()
            except OSError:
                self.error = self.error or "La source audio a été déconnectée."
            try:
                stream.close()
            except OSError:
                self.error = self.error or "La source audio n’a pas pu être fermée normalement."
        self._streams.clear()
        self._stop.set()
        if self._writer:
            self._writer.join(timeout=10)
            if self._writer.is_alive():
                raise RuntimeError("Le disque ne répond plus. Attendre la fin de l’écriture avant de quitter.")
        if self._audio:
            self._audio.terminate()
            self._audio = None
        if self.folder and self._data:
            if self._data["state"] == "recording":
                self._data["duration"] = max(0, time.perf_counter() - self.started)
            self._data["state"] = "interrupted" if self.error else "recorded"
            if not self.error and not any(t["chunks"] for t in self._data["tracks"] if t["source"] == "system"):
                warning = "Aucun son PC reçu sur la sortie sélectionnée (silence ou autre périphérique de lecture)."
                if warning not in self._data["warnings"]:
                    self._data["warnings"].append(warning)
            if self.error and self.error not in self._data["warnings"]:
                self._data["warnings"].append(self.error)
            self._save()
        self.active = False

    def check(self) -> str:
        for source, stamp in self._last_frame.items():
            if time.perf_counter() - stamp > .5:
                self.levels[source] = 0
        if self.active and not self.error:
            try:
                if any(not s.is_active() for s in self._streams):
                    self.error = "Une source audio s’est arrêtée. Vérifier le micro et la sortie Windows."
                elif time.perf_counter() - max(self.started, self._last_frame["microphone"]) > 3:
                    self.error = "Le microphone ne fournit plus d’audio. Vérifier le périphérique."
            except OSError:
                self.error = "Périphérique audio déconnecté."
        return self.error
