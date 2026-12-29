import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def recall(self, path: Path) -> bool:
    """Takes back the voices kept by remember. False when there are none to read: channels then start again."""
    import torch
    from transformers.models.nemotron3_diarization.modeling_nemotron3_diarization import Nemotron3DiarizationSpeakerCache
    try:
        # weights_only: tensors and numbers, never code from a file.
        kept = torch.load(path, weights_only=True)
        for source, values in kept.items():
            self._memory[source] = Nemotron3DiarizationSpeakerCache(self._model.config.streaming_config)
            vars(self._memory[source]).update(values)
        return True
    except FileNotFoundError:
        return False
    except Exception as exc:
        logger.warning("Voices kept with the meeting are unreadable: %s", exc)
        self._memory = {}
        return False
