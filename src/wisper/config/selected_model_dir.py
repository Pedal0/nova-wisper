from __future__ import annotations

from pathlib import Path

from wisper.engines.assets.cohere_dir import cohere_dir


def selected_model_dir(self, root: Path) -> Path:
    if self.backend == "parakeet":
        return root / self.model_dir
    return root / (self.cohere_model_dir or cohere_dir(self.cohere_model))
