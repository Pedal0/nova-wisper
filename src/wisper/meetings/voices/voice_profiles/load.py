from wisper.meetings.store.read_json import read_json


def load(self) -> dict:
    profiles = read_json(self.path)["profiles"] if self.path.exists() else {}
    if not isinstance(profiles, dict) or any(not isinstance(p, dict) or not isinstance(p.get("name"), str) for p in profiles.values()):
        raise ValueError("Registre des voix invalide")
    return profiles
