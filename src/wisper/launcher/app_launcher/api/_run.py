from __future__ import annotations

import logging
import os
import subprocess
import urllib.error
from pathlib import Path

from wisper.launcher._call_llm import _call_llm

logger = logging.getLogger(__name__)


def _run(self, text: str) -> None:
    """Background thread: call the LLM, parse the result, execute the action."""
    # Show what Nova heard while the LLM processes (wave bars + typewriter).
    # Strips the "nova" trigger word so only the intent is shown:
    #   "Nova lance Discord et Steam" → "lance Discord et Steam"
    preview = text.strip().rstrip(".,!?;:")
    if preview.lower().startswith("nova"):
        preview = preview[4:].lstrip(" ,").strip()
    self._overlay.flash(preview, duration_ms=30000)

    try:
        commands = _call_llm(text, [a["name"] for a in self._apps], self._llm)
    except urllib.error.HTTPError as exc:
        # Read the response body — it contains the provider's error message
        # (e.g. "model not found", "invalid API key") which is far more
        # useful than the bare HTTP status string.
        try:
            body = exc.read().decode(errors="replace")
        except Exception:
            body = ""
        logger.error("LLM HTTP %s %s — %s", exc.code, exc.reason, body)
        short = body[:120] if body else exc.reason
        self._overlay.flash(f"LLM {exc.code}: {short}", duration_ms=5000)
        return
    except urllib.error.URLError as exc:
        logger.error("LLM connection error: %s", exc)
        self._overlay.flash(
            f"Erreur LLM : {getattr(exc, 'reason', exc)}", duration_ms=3500
        )
        return
    except Exception as exc:
        logger.exception("Unexpected LLM error")
        self._overlay.flash(f"Erreur : {exc}", duration_ms=3500)
        return

    if not commands:
        self._overlay.flash("Réponse du LLM illisible.", duration_ms=3000)
        return

    feedback: list[str] = []
    not_found: list[str] = []

    for cmd in commands:
        app_name = cmd.get("app_name", "")
        action   = cmd.get("action", "")

        app = next(
            (a for a in self._apps if a["name"].lower() == app_name.lower()),
            None,
        )
        if app is None:
            logger.warning("LLM returned an app not in the registry: %r", app_name)
            not_found.append(app_name)
            continue

        verb = "Lancement de" if action == "open" else "Fermeture de"
        logger.info("%s %s (path: %s)", verb, app["name"], app["path"])
        feedback.append(f"{verb} {app['name']}")

        try:
            if action == "open":
                os.startfile(app["path"])  # noqa: S606
            elif action == "close":
                if app.get("exe"):
                    exe_name = app["exe"]
                else:
                    p = Path(app["path"])
                    exe_name = (p.stem + ".exe") if p.suffix.lower() == ".lnk" else p.name
                logger.info("taskkill /f /im %s", exe_name)
                subprocess.run(
                    ["taskkill", "/f", "/im", exe_name],
                    capture_output=True,
                    check=False,
                )
            else:
                logger.warning("LLM returned an unknown action: %r", action)
        except Exception as exc:
            logger.exception("Failed to %s %s", action, app["name"])
            feedback.append(f"Échec : {exc}")

    # Show one combined overlay message for all commands
    if not_found:
        feedback.append(f"Introuvable : {', '.join(not_found)}")
    if feedback:
        duration = 2000 + len(feedback) * 500
        self._overlay.flash(", ".join(feedback) + "…", duration_ms=duration)
