from __future__ import annotations


def save_llm(self, base_url: str, model: str, api_key: str | None) -> bool:
    """From the Paramètres window; `api_key=None` keeps the stored key."""
    self._llm["base_url"], self._llm["model"] = base_url.strip(), model.strip()
    if api_key is not None:
        self._llm["api_key"] = api_key.strip()
    return self._save()
