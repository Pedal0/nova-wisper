import queue
import shutil
import time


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
            except Exception:  # Disk or resampler (PyAV errors are not OSError): close the other track too.
                self.error = "Impossible de finaliser le disque. Les fichiers audio sont récupérables."
