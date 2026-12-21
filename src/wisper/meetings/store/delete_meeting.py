import shutil
from pathlib import Path

from wisper.meetings.store.read_json import read_json
from wisper.shared.files.write_json import write_json


def delete_meeting(folder: Path) -> None:
    manifest = folder / "meeting.json"
    data = read_json(manifest)
    # Keep the history entry until every audio file has actually been removed.
    for path in folder.iterdir():
        if path != manifest:
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()
    manifest.unlink()
    try:
        folder.rmdir()
    except OSError:
        write_json(manifest, data)
        raise
