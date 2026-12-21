import uuid

from wisper.meetings.voices.normalized import normalized
from wisper.shared.files.write_json import write_json


def remember(self, name: str, vectors: list, model: str, profile_id: str | None = None) -> str:
    if not name.strip() or not vectors:
        raise ValueError("Un nom et des passages vocaux fiables sont nécessaires.")
    profiles = self.load()
    key = profile_id or uuid.uuid4().hex
    previous = profiles.get(key, {})
    refs = previous.get("embeddings", []) if previous.get("model") == model else []
    profiles[key] = {"name": name.strip(), "model": model,
                     "embeddings": (refs + [normalized(v).tolist() for v in vectors])[-8:]}
    write_json(self.path, {"version": 1, "profiles": profiles})
    return key
