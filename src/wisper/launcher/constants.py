# ── Theme (matches notes.py) ──────────────────────────────────────────────────
_BG        = "#1e1e2e"
_FG        = "#cdd6f4"
_ITEM_BG   = "#313244"
_EDITOR_BG = "#252538"
_STAMP_FG  = "#6c7086"
_DEL_FG    = "#f38ba8"
_SAVE_FG   = "#a6e3a1"
_SEP       = "#45475a"
_EMPTY_FG  = "#585b70"

_DEFAULT_LLM: dict[str, str] = {
    "base_url": "https://api.openai.com/v1",
    "api_key": "",
    "model": "gpt-4o-mini",
}
_LLM_TIMEOUT = 15  # seconds
