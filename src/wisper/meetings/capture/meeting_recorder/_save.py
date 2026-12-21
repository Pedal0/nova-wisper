import time

from wisper.shared.files.write_json import write_json


def _save(self):
    if self.folder:
        if self._data is None:
            return
        if self._data["state"] == "recording":
            self._data["duration"] = max(0, time.perf_counter() - self.started)
        # Capture and inference each own a document: neither can overwrite the other's checkpoints.
        write_json(self.folder / "capture.json", {"version": 1, **{
            key: self._data[key] for key in ("state", "duration", "tracks", "warnings")}})
