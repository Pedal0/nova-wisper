from wisper.engines.assets.validate_model import validate_model
from wisper.startup._model_config import _model_config


def model_available(self, key: str) -> bool:
    target = _model_config(self.cfg, key)
    try:
        validate_model(target.selected_model_dir(self.root), target.backend, target.cohere_model)
        return True
    except FileNotFoundError:
        return False
