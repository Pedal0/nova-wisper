import sys
from pathlib import Path

import wisper


def test_no_module_shadows_the_standard_library():
    # `python src/wisper/app.py` puts src/wisper first on sys.path: a wisper/secrets.py hid the
    # stdlib `secrets` from huggingface_hub and broke Cohere in dev runs.
    names = {path.stem for path in Path(wisper.__file__).parent.glob("*.py")}
    assert not names & sys.stdlib_module_names
