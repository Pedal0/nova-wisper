from dataclasses import replace

from wisper.config.config import Config


def _model_config(cfg: Config, key: str) -> Config:
    if key == "parakeet":
        return replace(cfg, backend="parakeet")
    return replace(cfg, backend="cohere", cohere_model=key)
