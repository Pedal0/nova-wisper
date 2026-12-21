from __future__ import annotations

import json
import logging
import re
import urllib.request

from wisper.shared.http.check_api_url import check_api_url
from wisper.shared.http.open_api import open_api
from wisper.shared.free_models.call_with_fallback import call_with_fallback
from wisper.launcher._extract_commands import _extract_commands
from wisper.launcher.constants import _LLM_TIMEOUT

logger = logging.getLogger(__name__)


def _call_llm(text: str, app_names: list[str], llm_cfg: dict) -> list[dict]:
    """
    Single OpenAI-compatible POST to /v1/chat/completions.

    No tool calls — plain text response only, so this works with every model
    and every provider (OpenAI, Ollama, OpenRouter, OpenRouter free tier, etc.).

    Supports chained commands: "nova open Discord and Steam" returns two items.

    Returns list of {"app_name": "...", "action": "open"|"close"} dicts (empty on failure).
    Raises urllib.error.HTTPError / urllib.error.URLError on network failures.
    """
    system_prompt = (
        f"You control desktop applications. "
        f"Available apps: {app_names}. "
        "Based on the voice command, decide which apps to open or close. "
        "Words meaning OPEN: open, launch, start, ouvre, lance, démarre, ouvrir, lancer. "
        "Words meaning CLOSE: close, quit, exit, ferme, quitte, arrête, fermer, quitter. "
        "Reply ONLY with a JSON array — no prose, no markdown, no explanation. "
        "One element per app mentioned. Example: "
        '[{"app_name": "Discord", "action": "open"}, {"app_name": "Steam", "action": "open"}]'
    )

    payload = {
        "model": llm_cfg.get("model", "gpt-4o-mini"),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
        "temperature": 0,
    }

    # Accept either the bare base URL (https://openrouter.ai/api/v1) or a full
    # endpoint URL (https://openrouter.ai/api/v1/chat/completions) so the user
    # doesn't have to know the exact format.
    _base = llm_cfg.get("base_url", "").rstrip("/")
    check_api_url(_base)  # never send the key in clear to a remote host, even from an old launcher.json
    if _base.endswith("/chat/completions"):
        url = _base
    else:
        url = _base + "/chat/completions"

    def post(model: str) -> dict:
        logger.info("LLM request → %s  model=%s", url, model)
        req = urllib.request.Request(
            url,
            data=json.dumps({**payload, "model": model}).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {llm_cfg.get('api_key') or 'none'}",
            },
            method="POST",
        )
        with open_api(req, _LLM_TIMEOUT) as resp:
            return json.loads(resp.read())

    # A free OpenRouter model that is gone or busy gives way to another free one.
    data, _model = call_with_fallback(_base, payload["model"], post)

    choices = data.get("choices")
    if not choices:
        err = data.get("error")
        msg = err.get("message", str(err)) if isinstance(err, dict) else (err or "empty response")
        raise RuntimeError(f"LLM provider error: {msg}")

    content = choices[0]["message"].get("content", "") or ""

    # Reasoning models prepend a think-block before the actual answer.
    # Different models use different tag names. Strip them so _extract_commands
    # sees only the final answer, not incorrect JSON candidates in the reasoning.
    # Known formats:  <think>  <thinking>  <thought>  <reasoning>
    cleaned_content = re.sub(
        r"<(?:think|thinking|thought|reasoning)>.*?</(?:think|thinking|thought|reasoning)>",
        "",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    ).strip()

    commands = _extract_commands(cleaned_content)
    logger.info(
        "LLM response — raw: %r  →  parsed: %r",
        cleaned_content[:300],
        commands,
    )
    return commands
