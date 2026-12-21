from __future__ import annotations


def public_state(self, open_: bool, status: str = "", ok: bool = True) -> dict:
    """What the Rune Applications window receives: never the API key itself."""
    llm = self._llm
    return {
        "items": [{"name": a.get("name", ""), "path": a.get("path", ""), "exe": a.get("exe")} for a in self._apps],
        "llm": {"base_url": llm.get("base_url", ""), "model": llm.get("model", ""), "has_key": bool(llm.get("api_key"))},
        "open": open_,
        "status": {"text": status, "ok": ok} if status else None,
    }
