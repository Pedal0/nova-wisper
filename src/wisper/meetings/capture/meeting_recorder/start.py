import queue
import shutil
import threading
import time

import numpy as np

from wisper.meetings.capture.track_writer.track_writer import TrackWriter
from wisper.meetings.store.read_meeting import read_meeting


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
            track = {"source": source, "device": device["name"], "chunks": []}
            if self.folder:
                self._data["tracks"].append(track)
                # Converted on the writer thread: the audio callback only queues the native PCM.
                self._writers[source] = TrackWriter(self.folder, track, self._save, rate=rate, channels=channels)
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
