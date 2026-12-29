from pathlib import Path

from wisper.meetings.worker.diarizer.constants import FIFO, UPDATE_PERIOD


def __init__(self, directory: Path, num_threads: int) -> None:
    import torch
    from transformers import Nemotron3DiarizationForAudioFrameClassification, Nemotron3DiarizationProcessor
    torch.set_num_threads(num_threads)
    self._processor = Nemotron3DiarizationProcessor.from_pretrained(str(directory), local_files_only=True)
    self._model = Nemotron3DiarizationForAudioFrameClassification.from_pretrained(
        str(directory), local_files_only=True, dtype=torch.float32).eval()
    streaming = self._model.config.streaming_config
    streaming.fifo_length, streaming.speaker_cache_update_period = FIFO, UPDATE_PERIOD
    self._memory = {}  # track source -> what the model remembers of its voices
