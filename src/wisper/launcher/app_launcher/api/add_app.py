from __future__ import annotations


def add_app(self, name: str, path: str, exe: str | None) -> bool:
    """From the Rune window; False (and nothing saved) when the name is already taken."""
    name, path = name.strip(), path.strip()
    if not name or not path:
        self._show("Nom et chemin requis.", False)
        return False
    if any(a.get("name", "").lower() == name.lower() for a in self._apps):
        self._show(f"« {name} » existe déjà.", False)
        return False
    entry: dict = {"name": name, "path": path}
    if exe:
        entry["exe"] = exe
    self._apps.append(entry)
    if not self._save():
        self._apps.pop()
        return False
    self._show(f"« {name} » ajoutée.", True)
    return True
