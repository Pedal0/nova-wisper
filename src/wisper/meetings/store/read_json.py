import json
import time
from pathlib import Path


def read_json(path: Path) -> dict:
    for attempt in range(20):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            break
        except PermissionError:
            # Windows can briefly deny reads while another process replaces a checkpoint.
            if attempt == 19:
                raise
            time.sleep(.05)
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError(f"Format non pris en charge : {path.name}")
    return data
