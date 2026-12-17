import gc


def unload(self) -> None:
    with self._lock:
        self._model = self._processor = None
        gc.collect()
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
