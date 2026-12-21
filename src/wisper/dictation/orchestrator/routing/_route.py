from __future__ import annotations

import logging

from wisper.dictation.orchestrator.constants import _NOTE_RE, _NOVA_PREFIX_RE

logger = logging.getLogger(__name__)


def _route(self, full: str) -> None:

    # ── Command routing ────────────────────────────────────────────────────
    # Strip trailing punctuation: the ASR often appends "." or "," at the
    # end (e.g. "Nova note." / "Nova open discord."), which would break
    # end-anchored regex matches.  We only strip for routing; `full` is
    # left intact for text injection below.
    cleaned = full.rstrip(" .,!?;:")

    # 1. Note trigger — must be checked FIRST so "nova note" never reaches
    #    the app launcher.
    if self.note_callback:
        m = _NOTE_RE.match(cleaned)
        if m is not None:
            content = (m.group(1) or "").strip() or None
            logger.debug("Note trigger: %r", content)
            self.overlay.hide()
            self.note_callback(content)
            return

    # 2. App launcher trigger — any other "nova …" phrase.
    wake = _NOVA_PREFIX_RE.match(cleaned) if self.app_callback else None
    if wake is not None:
        # The launcher and its preview see "Nova", whatever variant was heard.
        command = "Nova" + full[wake.end():]
        logger.debug("App launcher trigger: %r", command)
        self.overlay.hide()
        self.app_callback(command)
        return

    if len(full) >= self.inject_min_chars:
        if self._cancelled.is_set():
            return
        logger.debug("Injecting: %r", full)
        self.overlay.inserting()
        self.injector.type(full)
        if not self._cancelled.is_set():
            self.overlay.inserted()
    else:
        logger.info("Empty/short transcription, nothing injected.")
        self.overlay.hide()
