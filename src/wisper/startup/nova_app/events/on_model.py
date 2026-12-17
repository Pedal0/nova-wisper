import logging

from wisper.config.save_settings import save_settings
from wisper.startup._model_config import _model_config

logger = logging.getLogger(__name__)


def on_model(self, key: str) -> None:
    with self.resource_lock:
        if self.quitting:
            return
        new = _model_config(self.cfg, key)
        if new == self.transcriber.config and (self.paused or self.transcriber.loaded):
            return
        save_settings(self.cfg_path, backend=new.backend, cohere_model=new.cohere_model)
        self.apply_config(new)
        self.transcriber.config, self.transcriber.backend = new, new.backend
        self.transcriber.unload()
        self.orch.cancel()
        logger.info("Model switched to %s (saved).", key)
        if self.paused or not self.listening or self.meeting_active:
            self.overlay.flash("Modèle enregistré : chargé à la reprise", duration_ms=2000)
            return
        self.overlay.flash("Chargement du modèle…", duration_ms=60000)
        try:
            self.transcriber.load()
        except Exception:
            self.overlay.flash("Échec du chargement du modèle (voir nova.log)", duration_ms=4000)
            raise
        self.announce_ready()
