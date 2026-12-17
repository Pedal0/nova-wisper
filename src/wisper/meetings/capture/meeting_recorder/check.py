import time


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
