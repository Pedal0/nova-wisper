import time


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
