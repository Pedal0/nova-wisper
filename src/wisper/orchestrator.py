from __future__ import annotations

import logging
import re
import threading
import time
from collections.abc import Callable

import numpy as np

logger = logging.getLogger(__name__)

# The wake word "Nova" as the speech models actually write it. They do not know
# the word and bend it: "Noval", "Novah", "Nauva", "Nowa", "No va", "Nôva"...
# Only close variants count, so ordinary words keep dictating: "Nous",
# "Novembre", "Nora", "Novel", "Novateur" and "novas" never match.
_WAKE = r"(?:n(?:o|ô|au)[vw](?:a|à|â)(?:h|t|l)?|no[\s-]+va)"

# Matches "nova note [optional content]" as the entire transcription.
# "note?" makes the trailing 'e' optional to catch ASR misrecognitions like
# "Nova Not" instead of "Nova note".  "s?" additionally accepts "notes".
# Examples that match:
#   "nova note buy milk"       → group(1) = "buy milk"   (save + open)
#   "Nova note, call dentist"  → group(1) = "call dentist"
#   "Nova Not buy milk"        → group(1) = "buy milk"   (ASR variant)
#   "nova notes"               → group(1) = None          (open notepad only)
#   "nova note"                → group(1) = None
# "nova notebook" does NOT match ("book" cannot follow without a space/comma).
_NOTE_RE = re.compile(
    rf"^{_WAKE}[,\s]*note?s?(?:[,\s]+(.+))?$",
    re.IGNORECASE | re.DOTALL,
)

# Matches any utterance that begins with the word "nova" — used to route
# voice commands to the app launcher when the note trigger didn't fire.
# Examples: "nova open discord", "nova ferme chrome", "nova launch spotify"
_NOVA_PREFIX_RE = re.compile(rf"^{_WAKE}\b", re.IGNORECASE)

_SENTENCE_END = (".", "?", "!", "…")
_CLAUSE_END = (",", ";", ":")
_MIN_REST_SEC = 1.0      # audio kept after a cut: shorter remainders decode badly
_STABLE_TAIL_SEC = 2.0   # forced cuts stay out of the still-changing end of the window


def _joined(tokens) -> str:
    return "".join(token for token, *_ in tokens).strip()


def _spoken_until(tokens) -> float:
    """End of the last word: in a silence the model puts the final period at the end of the window."""
    words = [t for t in tokens if any(c.isalnum() for c in t[0])]
    return words[-1][1] + words[-1][2] if words else 0.0


def _between(last, nxt) -> float:
    """Cut time between two tokens (token, start, duration)."""
    # Word-start timestamps land ~0.1-0.3 s before the sound (measured): never cut after them.
    middle = (last[1] + last[2] + nxt[1]) / 2
    return max(last[1], min(middle, nxt[1] - .1))


class Orchestrator:
    """State machine: IDLE → CAPTURE → FINALISE → INJECT → IDLE."""

    def __init__(
        self,
        audio,
        transcriber,
        overlay,
        injector,
        partial_interval_sec: float = 2.0,
        inject_min_chars: int = 1,
        note_callback: Callable[[str | None], None] | None = None,
        app_callback: Callable[[str], None] | None = None,
        realtime_typing: bool = True,
        silence_sec: float = 0.6,
        silence_threshold: float = 0.01,
        max_chunk_sec: float = 12.0,
        sample_rate: int = 16000,
        live_preview: bool = True,
        error_callback: Callable[[Exception], None] | None = None,
    ) -> None:
        self.audio = audio
        self.transcriber = transcriber
        self.overlay = overlay
        self.injector = injector
        self.partial_interval_sec = partial_interval_sec
        self.inject_min_chars = inject_min_chars
        self.note_callback = note_callback
        self.app_callback = app_callback
        self.realtime_typing = realtime_typing
        self.silence_sec = silence_sec
        self.silence_threshold = silence_threshold
        self.max_chunk_sec = max_chunk_sec
        self.sample_rate = sample_rate
        self.live_preview = live_preview
        self.error_callback = error_callback
        self._lifecycle_lock = threading.RLock()
        self._cancelled = threading.Event()
        self._capturing = False
        self._partial_stop = threading.Event()
        self._partial_thread: threading.Thread | None = None
        self._offset = 0          # samples already transcribed and dropped
        self._committed = ""      # transcribed chunks, buffered until key release
        self._last_partial = ""
        self._preview_audio: np.ndarray | None = None
        self._next_preview = 0.0
        # Word times available (the model process may still answer None: Cohere without torchaudio).
        self._timed = hasattr(transcriber, "transcribe_timed")
        self._lowercase_next = False  # last cut fell inside a sentence
        self._heard = None            # (tokens, seconds) of the last decode that heard words, from _offset

    def on_press(self) -> None:
        # A previous release may still be decoding on the hotkey callback thread.
        if not self._lifecycle_lock.acquire(blocking=False):
            return
        try:
            if self._capturing:
                return
            self._cancelled.clear()
            self._offset = 0
            self._committed = ""
            self._last_partial = ""
            self._preview_audio = None
            self._next_preview = time.monotonic() + self.partial_interval_sec
            self._timed = hasattr(self.transcriber, "transcribe_timed")  # the model may have been switched
            self._lowercase_next = False
            self._heard = None
            self.audio.start()
            self._capturing = True
            self.overlay.show()
            self._partial_stop.clear()
            self._partial_thread = threading.Thread(target=self._partial_loop, daemon=True)
            self._partial_thread.start()
        finally:
            self._lifecycle_lock.release()

    def _partial_loop(self) -> None:
        # Detect completed phrases promptly even when previews are spaced several seconds apart.
        while not self._partial_stop.wait(min(.1, self.partial_interval_sec)):
            try:
                self._tick_partial()
            except Exception as exc:
                logger.exception("error in partial transcription loop")
                self._cancelled.set()
                self._partial_stop.set()
                failed_thread = threading.current_thread()
                def abort(error=exc):
                    with self._lifecycle_lock:
                        # A release may already have cleaned up this capture.
                        if self._partial_thread is failed_thread:
                            self.cancel()
                            if self.error_callback:
                                self.error_callback(error)
                threading.Thread(target=abort, daemon=True).start()
                return

    def _tick_partial(self) -> None:
        """One partial pass: either close a chunk, or refresh the preview.

        Chunks bounded by sentence ends (engines with word times) or by
        silence (without), force-split when too long, are transcribed
        once, buffered, and their audio dropped — decodes stay
        short no matter how long the dictation runs.  Nothing is typed until
        the key is released; the overlay is the live preview.
        """
        seg = self.audio.snapshot(self._offset)
        if seg.size == 0:
            return

        if self.realtime_typing and self.live_preview and self._timed:
            if time.monotonic() < self._next_preview:
                return
            handled = self._tick_sentences(seg)
            if handled:
                return
            # None: no word times (Cohere without torchaudio), for good.  False: empty decode, which Parakeet int8
            # sometimes returns for real speech: this once, split at pauses below, decoding the chunk alone.
            self._timed = handled is not None

        if self.realtime_typing:
            limit = int(self.sample_rate * self.max_chunk_sec)
            split = self._completed_phrase(seg[:limit])
            if split:
                self._commit_chunk(seg, split)
                return

            # No pause for too long: force a split at the quietest point —
            # long windows lag AND make the multilingual model drift to the
            # wrong language.
            if seg.size > limit:
                self._commit_chunk(seg, self._quietest_split(seg[:limit]))
                return

        if not self.live_preview or time.monotonic() < self._next_preview:
            return
        text = self._decode(seg)
        self._preview_audio = seg
        self._next_preview = time.monotonic() + self.partial_interval_sec
        if text != self._last_partial:
            self._last_partial = text
            self._preview(text)

    def _tick_sentences(self, seg: np.ndarray) -> bool | None:
        """Preview, and commit up to the last sentence the model itself ended.

        Pauses lie: people stop mid-sentence and run sentences together.
        The model's punctuation, with its token timestamps, says where a
        sentence ended and when, so the cut lands between two words and the
        next window starts on a fresh sentence.  Returns None when the
        engine has no timestamps, False to split at pauses instead.
        """
        timed = getattr(self.transcriber, "transcribe_timed", None)
        tokens = timed(seg) if timed else None
        if tokens is None:
            return None
        self._next_preview = time.monotonic() + self.partial_interval_sec
        seconds = window = seg.size / self.sample_rate
        if tokens:
            self._heard = tokens, seconds
            self._preview_audio = seg
        elif window <= self.max_chunk_sec:
            # Parakeet int8 sometimes hears nothing in a window of real speech; a slightly longer one
            # usually works.  Never act on an empty decode.
            return True
        elif self._heard and self._heard[0]:
            tokens, seconds = self._heard  # too long already: cut within what the last decode heard
        else:
            return False  # nothing heard yet: split at the quietest point, decoding the chunk alone
        cut = self._sentence_cut(tokens, seconds)
        if cut is None and window > self.max_chunk_sec:
            cut = self._word_gap_cut(tokens, seconds)
        if cut is None:
            text = _joined(tokens)
        else:
            count, at = cut
            head, text = _joined(tokens[:count]), _joined(tokens[count:])  # text: what the next decode should agree with
            self._commit(head, int(at * self.sample_rate))
            self._heard = [(t, start - at, d) for t, start, d in tokens[count:]], seconds - at
            if head:
                # Cut inside a sentence: the next window opens with a capital that the model, seeing the context, did not write.
                self._lowercase_next = not head.endswith(_SENTENCE_END) and text[:1].islower()
        if text != self._last_partial or cut is not None:
            self._last_partial = text
            self._preview(text)
        return True

    def _sentence_cut(self, tokens, seconds: float) -> tuple[int, float] | None:
        """(tokens to commit, cut time) after the last settled sentence end."""
        for i in range(len(tokens) - 2, -1, -1):
            if not tokens[i][0].rstrip().endswith(_SENTENCE_END):
                continue
            at = _between(tokens[i], tokens[i + 1])
            # The previous decode must agree: a period at the edge of the window is often a guess.
            if seconds - at >= _MIN_REST_SEC and self._last_partial.startswith(_joined(tokens[:i + 1])):
                return i + 1, at
        # Sentence ended, then a long silence in two decodes: keep it all and drop the silence,
        # so a pause before the key release leaves little to decode.
        if (seconds - _spoken_until(tokens) >= _STABLE_TAIL_SEC and tokens[-1][0].rstrip().endswith(_SENTENCE_END)
                and self._last_partial == _joined(tokens)):
            return len(tokens), seconds - _MIN_REST_SEC
        return None

    def _word_gap_cut(self, tokens, seconds: float) -> tuple[int, float] | None:
        """No sentence end for too long: cut in the widest silence, after a comma if possible."""
        best = None  # (score, tokens to commit, cut time)
        silence = seconds - _spoken_until(tokens)
        if silence >= _STABLE_TAIL_SEC and self._last_partial == _joined(tokens):
            best = (silence + 1, len(tokens), seconds - _MIN_REST_SEC)  # after the last word: keep it all
        if best is None or tokens[0][1] > best[0]:
            best = (tokens[0][1], 0, max(0.0, tokens[0][1] - .5))  # before the first word: drop the silence only
        for i, nxt in enumerate(tokens[1:]):
            if nxt[1] > seconds - _STABLE_TAIL_SEC:
                break
            if not nxt[0].startswith(" "):
                continue  # inside a word
            end = tokens[i][1] + tokens[i][2]
            score = nxt[1] - end + (.5 if tokens[i][0].rstrip().endswith(_CLAUSE_END) else 0)
            if score >= best[0]:
                best = (score, i + 1, _between(tokens[i], nxt))
        return best[1:]

    def _completed_phrase(self, seg: np.ndarray) -> int:
        """Find a pause even if speech resumed while the previous decode was running."""
        hop = max(1, self.sample_rate // 50)
        frames = seg[:seg.size // hop * hop].reshape(-1, hop)
        if not frames.size:
            return 0
        level = min(self.silence_threshold, float(np.sqrt(np.mean(seg ** 2))) * .1)
        quiet = np.sqrt(np.mean(frames ** 2, axis=1)) <= level
        edges = np.diff(np.r_[0, quiet, 0].astype(np.int8))
        starts, ends = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
        pauses = ends[((ends - starts) * hop >= self.silence_sec * self.sample_rate)
                      & (starts * hop >= self.sample_rate // 2)]
        return int(pauses[-1] * hop) if pauses.size else 0

    def _decode(self, samples: np.ndarray) -> str:
        if not samples.size or not np.any(samples):
            return ""
        previous = self._preview_audio
        if previous is not None and samples.size >= previous.size and np.array_equal(samples[:previous.size], previous):
            tail = samples[previous.size:]
            # Only digital silence is safe to skip; an amplitude cutoff can erase quiet words.
            if not tail.size or (not np.any(previous[-self.sample_rate // 10:]) and not np.any(tail)):
                return self._last_partial
        return self.transcriber.transcribe(samples).strip()

    def _commit_chunk(self, seg: np.ndarray, split: int) -> None:
        """Transcribe seg[:split], buffer the text, drop that audio."""
        self._commit(self._decode(seg[:split]), split)
        self._last_partial = ""
        self._next_preview = time.monotonic() + self.partial_interval_sec
        self.overlay.update(self._committed)

    def _commit(self, text: str, split: int) -> None:
        """Buffer the text of the first `split` samples and drop that audio."""
        self._offset += split
        if text:
            self._committed += (" " if self._committed else "") + self._continued(text)
            self._lowercase_next = False
            logger.debug("Chunk buffered: %r", text)
        self._preview_audio = None
        self._heard = None

    def _preview(self, text: str) -> None:
        """Overlay shows buffered chunks + the live, self-correcting tail."""
        if self._committed:
            text = self._committed + " " + self._continued(text)
        self.overlay.update(text)

    def _settle(self) -> None:
        """At release, keep the words the last preview was sure of: only its end and what followed is decoded.

        The last sentences are not committed yet when the key goes up right after speaking; decoding them
        all again would make a slow engine (Cohere on CPU) keep the user waiting.
        """
        if not self._heard:
            return
        tokens, seconds = self._heard
        for i in range(len(tokens) - 1, 0, -1):
            if tokens[i][0].startswith(" ") and tokens[i][1] <= seconds - _MIN_REST_SEC:
                head, rest = _joined(tokens[:i]), _joined(tokens[i:])
                self._commit(head, int(_between(tokens[i - 1], tokens[i]) * self.sample_rate))
                self._lowercase_next = not head.endswith(_SENTENCE_END) and rest[:1].islower()
                self._last_partial = rest
                return

    def _continued(self, text: str) -> str:
        return text[:1].lower() + text[1:] if self._lowercase_next else text

    def _quietest_split(self, seg: np.ndarray) -> int:
        """Sample index of the lowest-energy ~0.25s window in the middle of seg.

        ponytail: coarse hop scan — a breath between words is enough of a dip;
        if speech is truly continuous the cut may land mid-word.
        """
        win = int(self.sample_rate * 0.25)
        lo = int(seg.size * 0.3)
        hi = int(seg.size * 0.9) - win
        best, best_rms = seg.size, float("inf")
        for s in range(lo, max(hi, lo + 1), win // 2):
            rms = float(np.sqrt(np.mean(seg[s:s + win] ** 2)))
            if rms < best_rms:
                best_rms, best = rms, s + win // 2
        return best

    def on_release(self) -> None:
        with self._lifecycle_lock:
            if not self._capturing:
                return
            self._capturing = False
            self._partial_stop.set()
            released = time.perf_counter()
            routed = False
            try:
                # Stop the microphone immediately, not after a slow model finishes.
                stopped_offset = self._offset
                samples = self.audio.stop(stopped_offset)
                self.overlay.processing()
                self._join_partial()
                if self._cancelled.is_set():
                    return
                self._settle()
                # Parakeet int8 sometimes returns nothing for real speech: keep what the preview showed.
                tail = self._continued(self._decode(samples[self._offset - stopped_offset:]) or self._last_partial)
                full = self._committed + (" " if self._committed and tail else "") + tail
                if not self._cancelled.is_set():
                    self.overlay.final(full)
                    if self._cancelled.is_set():
                        return
                    self._route(full)
                    routed = True
                    logger.info("Dictation finalized in %.3fs (%d characters)", time.perf_counter() - released, len(full))
            except Exception:
                logger.exception("Final transcription failed; no text injected")
                raise
            finally:
                self._join_partial()
                self._preview_audio = None
                if not routed:
                    self.overlay.hide()

    def _join_partial(self) -> None:
        if self._partial_thread is not None:
            # Never race a preview with final decoding or model unload.
            self._partial_thread.join()
            self._partial_thread = None

    def cancel(self) -> None:
        """Stop capture/decoding before pausing or quitting; discard pending text."""
        self._cancelled.set()
        self._partial_stop.set()
        with self._lifecycle_lock:
            try:
                if self._capturing:
                    self._capturing = False
                    self.audio.stop()
            finally:
                self._join_partial()
                self._preview_audio = None
                self.overlay.hide()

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
