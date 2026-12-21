from wisper.config.config import Config


def _model_key(cfg: Config) -> str:
    return "parakeet" if cfg.backend == "parakeet" else cfg.cohere_model
