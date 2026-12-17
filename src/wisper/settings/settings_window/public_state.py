from wisper.settings.constants import ASSISTANT, CHOICES, NOTES, SECTIONS
from wisper.settings.model_statuses import model_statuses
from wisper.shared.api_key.load_api_key import load_api_key


def public_state(self) -> dict:
    cfg = self.get_config()
    sections = []
    for title, fields in SECTIONS.items():
        items = []
        for key, label in fields:
            value = getattr(cfg, key)
            kind = "bool" if isinstance(value, bool) else "choice" if key in CHOICES else "text"
            items.append({"key": key, "label": label, "kind": kind, "value": value if kind == "bool" else str(value),
                          "choices": list(CHOICES.get(key, ()))})
        sections.append({"title": title, "fields": items,
                         "note": model_statuses(self.root) if title == "Modèles" else NOTES.get(title, "")})
    state = {"sections": sections, "has_key": False, "startup": None, "open": True, "status": None}
    if self.launcher:
        llm = self.launcher.public_state(False)["llm"]
        sections.append({"title": "Assistant", "note": NOTES["Assistant"], "fields": [
            {"key": key, "label": label, "kind": "text", "value": llm[name], "choices": []} for key, label, name in ASSISTANT]})
        state["assistant_has_key"] = llm["has_key"]
    try:
        state["has_key"] = bool(load_api_key(cfg.summary_base_url))
    except (OSError, ValueError) as exc:
        state["status"] = {"text": str(exc), "ok": False}
    if self.startup_cmd:
        from wisper.shared.windows_startup.startup_enabled import startup_enabled
        state["startup"] = startup_enabled()
    return state
