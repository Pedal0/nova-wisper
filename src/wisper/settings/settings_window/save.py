from __future__ import annotations

from wisper.settings.constants import ASSISTANT, SAVED
from wisper.shared.http.check_api_url import check_api_url


def save(self, values: dict, api_key: str | None = None, startup: bool | None = None,
         assistant_key: str | None = None) -> None:
    """Rune's Enregistrer: no new key keeps the stored one; an empty string removes it."""
    try:
        if self.launcher and ASSISTANT[0][0] in values:
            try:
                check_api_url(str(values[ASSISTANT[0][0]]).strip())  # the key goes there: same rules as Compte rendu
            except ValueError as exc:
                raise ValueError(f"Assistant : {exc}") from None
        key = self._apply(values, api_key, startup)
    except (ValueError, TypeError, OSError, RuntimeError) as exc:
        self.publish({"status": {"text": str(exc), "ok": False}})
        return
    state = {"status": {"text": SAVED, "ok": True}, "has_key": bool(key)}
    if self.launcher and ASSISTANT[0][0] in values:
        base_url, model = (str(values.get(key, "")) for key, _, _ in ASSISTANT)
        if not self.launcher.save_llm(base_url, model, assistant_key):
            state["status"] = {"text": "Assistant : réglages non enregistrés (launcher.json).", "ok": False}
        state["assistant_has_key"] = self.launcher.public_state(False)["llm"]["has_key"]
    self.publish(state)
