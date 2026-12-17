from __future__ import annotations

import threading


def handle(self, text: str) -> None:
    """
    Thread-safe.  Route a voice command through the LLM and execute the action.

    If the LLM config is missing or no apps are registered, opens the
    settings popup with an explanatory message instead of crashing.
    """
    if not self._llm.get("api_key"):
        self._schedule(
            lambda: self._open_window(
                status="Clé API non configurée.", ok=False
            )
        )
        return
    if not self._apps:
        self._schedule(
            lambda: self._open_window(
                status="Aucune application enregistrée. Ajoutes-en une d’abord.", ok=False
            )
        )
        return
    threading.Thread(target=self._run, args=(text,), daemon=True).start()
