import importlib.metadata
import sys
from pathlib import Path

import wisper

SRC = Path(wisper.__file__).parent
NAMES = {p.stem for p in SRC.glob("*.py")} | {p.name for p in SRC.iterdir() if p.is_dir() and p.name != "__pycache__"}


def test_no_module_shadows_the_standard_library():
    # `python src/wisper/app.py` puts src/wisper first on sys.path: a wisper/secrets.py hid the
    # stdlib `secrets` from huggingface_hub and broke Cohere in dev runs.
    assert not NAMES & sys.stdlib_module_names


def test_no_top_level_name_shadows_an_installed_package():
    assert not NAMES & set(importlib.metadata.packages_distributions())
