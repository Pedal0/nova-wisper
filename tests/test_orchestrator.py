# tests/test_orchestrator.py
import numpy as np
import threading
import pytest

from wisper.dictation.orchestrator.orchestrator import Orchestrator


class FakeAudio:
    def __init__(self):
        self.started = False
        self._buf = np.zeros(0, dtype=np.float32)
    def start(self): self.started = True
    def snapshot(self, start=0): return self._buf[start:]
    def stop(self, start=0):
        self.started = False
        return np.ones(16000, dtype=np.float32)[start:]  # 1s de "parole"


class FakeTranscriber:
    def transcribe(self, samples, sample_rate=16000):
        return "" if samples.size == 0 else "bonjour ceci est un test"


class FakeOverlay:
    def __init__(self):
        self.shown = False; self.hidden = False; self.texts = []; self.stages = []
    def show(self): self.shown = True; self.stages.append("listening")
    def update(self, t): self.texts.append(t)
    def processing(self): self.stages.append("processing")
    def final(self, t): self.stages.append(("final", t))
    def inserting(self): self.stages.append("inserting")
    def inserted(self): self.stages.append("inserted")
    def hide(self): self.hidden = True; self.stages.append("hidden")


class FakeInjector:
    def __init__(self): self.typed = []
    def type(self, t): self.typed.append(t)


def test_empty_preview_and_chunk_clear_previously_displayed_text():
    orch = make_orch()
    orch.audio._buf = np.ones(48000, dtype=np.float32)
    orch._tick_partial()
    assert orch.overlay.texts[-1]
    orch.transcriber.transcribe = lambda *args: ""
    orch.audio._buf = np.ones(64000, dtype=np.float32)
    orch._next_preview = 0
    orch._tick_partial()
    assert orch.overlay.texts[-1] == ""
    orch._last_partial = "old preview"
    orch._committed = "accepted"
    orch._commit_chunk(orch.audio._buf, 48000)
    assert orch.overlay.texts[-1] == "accepted" and orch._last_partial == ""


def test_empty_transcript_never_injects_or_routes_commands():
    orch = make_orch()
    orch.partial_interval_sec = 60
    routed = []
    orch.note_callback = orch.app_callback = routed.append
    orch.transcriber.transcribe = lambda *args: ""
    orch.on_press()
    orch.on_release()
    assert not orch.injector.typed and not routed


def make_orch():
    return Orchestrator(
        audio=FakeAudio(), transcriber=FakeTranscriber(),
        overlay=FakeOverlay(), injector=FakeInjector(),
        partial_interval_sec=0.05, inject_min_chars=1,
    )


def test_press_starts_capture_and_shows_overlay():
    o = make_orch()
    o.on_press()
    assert o.audio.started is True
    assert o.overlay.shown is True
    o.on_release()  # cleanup


def test_release_transcribes_hides_and_injects():
    o = make_orch()
    o.on_press()
    o.on_release()
    assert o.overlay.stages == ["listening", "processing", ("final", "bonjour ceci est un test"),
                                "inserting", "inserted"]
    assert not o.overlay.hidden
    assert o.injector.typed == ["bonjour ceci est un test"]


def test_release_without_press_does_nothing():
    o = make_orch()
    o.on_release()
    assert o.injector.typed == []


def test_insertion_failure_never_announces_success():
    o = make_orch()
    o.injector.type = lambda _: (_ for _ in ()).throw(RuntimeError("target unavailable"))
    o.on_press()
    with pytest.raises(RuntimeError, match="target unavailable"):
        o.on_release()
    assert o.overlay.stages[-2:] == ["inserting", "hidden"]
    assert "inserted" not in o.overlay.stages


def test_cancellation_during_injection_does_not_announce_success():
    o = make_orch()
    o.injector.type = lambda _: o._cancelled.set()
    o.on_press()
    o.on_release()
    assert "inserted" not in o.overlay.stages
    o.cancel()
    assert o.overlay.hidden


def test_cancellation_after_final_does_not_inject():
    o = make_orch()
    o.overlay.final = lambda _: o._cancelled.set()
    o.on_press()
    o.on_release()
    assert not o.injector.typed and o.overlay.hidden


def test_empty_transcription_not_injected():
    o = make_orch()
    o.transcriber = FakeTranscriber()
    o.audio.stop = lambda start=0: np.zeros(0, dtype=np.float32)  # buffer vide
    o.on_press()
    o.on_release()
    assert o.injector.typed == []


# ── Découpage en chunks (silence / longueur max) ─────────────────────────────

def speech_then_silence(speech_sec=2.0, silence_sec=0.8):
    """2s de 'parole' (bruit) suivie d'un silence qui clôt le chunk."""
    rng = np.random.default_rng(0)
    speech = (rng.standard_normal(int(16000 * speech_sec)) * 0.3).astype(np.float32)
    silence = np.zeros(int(16000 * silence_sec), dtype=np.float32)
    return np.concatenate([speech, silence])


def make_rt_orch(text="bonjour tout le monde", app_callback=None, extra_tail=None):
    buf = speech_then_silence()
    stop_buf = np.concatenate([buf, extra_tail]) if extra_tail is not None else buf

    class Audio(FakeAudio):
        def snapshot(self, start=0):
            return buf[start:]
        def stop(self, start=0):
            return stop_buf[start:]

    class Tr:
        def transcribe(self, samples, sample_rate=16000):
            return "" if samples.size == 0 else text

    o = Orchestrator(
        audio=Audio(), transcriber=Tr(),
        overlay=FakeOverlay(), injector=FakeInjector(),
        partial_interval_sec=0.05, app_callback=app_callback,
    )
    o._capturing = True  # simule on_press sans thread
    return o


def test_silence_bounded_chunk_is_buffered_not_typed():
    o = make_rt_orch()
    o._tick_partial()
    assert o.injector.typed == []      # rien tapé pendant la dictée
    assert o._committed == "bonjour tout le monde"
    assert o._offset > 0               # audio du chunk retiré de la fenêtre


def test_quiet_speech_is_previewed_until_an_actual_pause():
    o = make_orch()
    rng = np.random.default_rng(8)
    o.audio._buf = (rng.standard_normal(32000) * 0.003).astype(np.float32)
    o._tick_partial()
    assert o._offset == 0
    assert o._committed == ""
    assert o.overlay.texts
    o.audio._buf = np.concatenate([o.audio._buf, np.zeros(12800, dtype=np.float32)])
    o._tick_partial()
    assert o._offset == len(o.audio._buf)
    assert o._committed == "bonjour ceci est un test"


def test_release_types_chunks_plus_tail_in_one_shot():
    extra = np.ones(16000, dtype=np.float32)  # 1s de parole après le chunk
    o = make_rt_orch(extra_tail=extra)
    o._tick_partial()          # chunk bufferisé, offset = fin du snapshot
    o.on_release()
    assert o.injector.typed == ["bonjour tout le monde bonjour tout le monde"]


def test_release_after_chunk_with_empty_tail():
    o = make_rt_orch()
    o._tick_partial()
    o.on_release()             # tail vide → juste le chunk
    assert o.injector.typed == ["bonjour tout le monde"]


def test_nova_command_routed_even_when_chunked():
    calls = []
    o = make_rt_orch(text="nova open discord", app_callback=calls.append)
    o._tick_partial()          # la commande part dans le buffer de chunks
    assert o.injector.typed == []
    o.on_release()
    assert calls == ["Nova open discord"]  # wake word normalized for the launcher
    assert o.injector.typed == []


def test_nova_note_hides_dictation_before_opening_note():
    o = make_rt_orch(text="nova note acheter du pain")
    received = []
    o.note_callback = lambda content: received.append((content, o.overlay.hidden))
    o.on_release()
    assert received == [("acheter du pain", True)]
    assert not o.injector.typed and "inserted" not in o.overlay.stages


@pytest.mark.parametrize("seconds", [14, 40])
def test_long_speech_without_pause_is_force_split(seconds):
    rng = np.random.default_rng(1)
    speech = (rng.standard_normal(16000 * seconds) * 0.3).astype(np.float32)
    dip_at = 16000 * 7
    speech[dip_at:dip_at + 8000] = 0.0  # respiration au milieu

    class Audio(FakeAudio):
        def snapshot(self, start=0):
            return speech[start:]
        def stop(self, start=0):
            return speech[start:]

    class Tr:
        def transcribe(self, samples, sample_rate=16000):
            return "" if samples.size == 0 else "premiere partie"

    o = Orchestrator(
        audio=Audio(), transcriber=Tr(),
        overlay=FakeOverlay(), injector=FakeInjector(),
        max_chunk_sec=12.0,
    )
    o._capturing = True
    o._tick_partial()
    assert o.injector.typed == []
    assert o._committed == "premiere partie"
    # coupe dans la respiration (7s-7.5s), pas au bord
    assert abs(o._offset - (dip_at + 4000)) < 8000


def test_realtime_disabled_keeps_single_final_injection():
    o = make_rt_orch()
    o.realtime_typing = False
    o._tick_partial()
    assert o.injector.typed == []
    o.on_release()
    assert o.injector.typed == ["bonjour tout le monde"]


def test_no_preview_still_commits_phrases_at_silence():
    o = make_rt_orch()
    o.live_preview = False
    o._tick_partial()
    o.on_release()
    assert o.injector.typed == ["bonjour tout le monde"]


def test_release_reuses_inflight_preview_and_blocks_new_capture():
    o = make_orch()
    entered, finish, stopped = threading.Event(), threading.Event(), threading.Event()
    calls = []
    o.audio._buf = np.ones(16000, dtype=np.float32)
    stop = o.audio.stop

    def stop_audio(start=0):
        result = stop(start)
        stopped.set()
        return result

    def decode(samples, sample_rate=16000):
        calls.append(len(samples))
        if len(calls) == 1:
            entered.set()
            assert finish.wait(5)
        return "bonjour"

    o.audio.stop = stop_audio
    o.transcriber.transcribe = decode
    o.on_press()
    release = threading.Thread(target=o.on_release)
    try:
        assert entered.wait(5)
        release.start()
        assert stopped.wait(5), "microphone must stop before waiting for inference"
        o.on_press()  # must not reset state during finalization
        assert not o.audio.started
        assert len(calls) == 1
    finally:
        finish.set()
        if release.ident:
            release.join(5)
        o.cancel()
    assert not release.is_alive()
    assert calls == [16000]
    assert o.injector.typed == ["bonjour"]
    assert o._preview_audio is None


@pytest.mark.parametrize("tail_level", [0, .00001, .003, .3])
def test_preview_cache_reuses_silence_but_decodes_even_quiet_appended_speech(tail_level):
    o = make_orch()
    o.audio._buf = speech_then_silence(silence_sec=.2)
    calls = []
    def decode(samples):
        calls.append(len(samples))
        return "début" if len(calls) == 1 else "début et suite"
    o.transcriber.transcribe = decode
    o._tick_partial()
    o._next_preview = 0
    o._tick_partial()
    assert len(calls) == 1  # unchanged preview
    o.audio._buf = np.concatenate([o.audio._buf, np.full(1600, tail_level, dtype=np.float32)])
    o.audio.stop = o.audio.snapshot
    o._capturing = True
    o.on_release()
    assert len(calls) == (1 if tail_level == 0 else 2)
    assert o.injector.typed == (["début"] if tail_level == 0 else ["début et suite"])


def test_pause_is_committed_after_speech_has_already_resumed():
    o = make_orch()
    first = speech_then_silence()
    o.audio._buf = np.concatenate([first, np.ones(16000, dtype=np.float32)])
    o.audio.stop = o.audio.snapshot
    o._next_preview = float("inf")  # phrase detection is independent of preview cadence
    o._capturing = True
    sizes = []
    def decode(samples):
        sizes.append(len(samples))
        return "première phrase" if len(sizes) == 1 else "deuxième phrase"
    o.transcriber.transcribe = decode
    o._tick_partial()
    assert o._offset == len(first)
    o.on_release()
    assert sizes == [len(first), 16000]
    assert o.injector.typed == ["première phrase deuxième phrase"]


def test_release_during_chunk_commit_does_not_duplicate_or_drop_audio():
    o = make_rt_orch(extra_tail=np.ones(16000, dtype=np.float32))
    entered, finish = threading.Event(), threading.Event()
    lengths = []
    def decode(samples):
        lengths.append(len(samples))
        if len(lengths) == 1:
            entered.set()
            assert finish.wait(5)
        return "phrase"
    o.transcriber.transcribe = decode
    o._partial_thread = threading.Thread(target=o._tick_partial)
    o._partial_thread.start()
    release = threading.Thread(target=o.on_release)
    try:
        assert entered.wait(5)
        release.start()
        assert o._partial_stop.wait(5)
    finally:
        finish.set()
        release.join(5)
    assert not release.is_alive()
    assert lengths == [len(speech_then_silence()), 16000]
    assert o.injector.typed == ["phrase phrase"]


def test_cancel_stops_microphone_without_injecting():
    o = make_orch()
    o.on_press()
    o.cancel()
    o.on_release()
    assert not o.audio.started
    assert o.overlay.hidden
    assert o.injector.typed == []


def test_dictation_hud_hides_before_launcher_shows_its_status():
    o = make_rt_orch(text="nova ouvre le navigateur")

    def launch(text):
        assert o.overlay.hidden
        o.overlay.hidden = False  # the launcher displays its own status message

    o.app_callback = launch
    o.on_release()
    assert not o.overlay.hidden


def test_cancel_during_final_decode_discards_text_and_can_resume():
    o = make_orch()
    entered, finish = threading.Event(), threading.Event()

    def decode(samples):
        entered.set()
        assert finish.wait(5)
        return "must be discarded"

    o.transcriber.transcribe = decode
    o.on_press()
    release = threading.Thread(target=o.on_release)
    cancel = threading.Thread(target=o.cancel)
    release.start()
    try:
        assert entered.wait(5)
        cancel.start()
        assert o._cancelled.wait(5)
    finally:
        finish.set()
        release.join(5)
        if cancel.ident:
            cancel.join(5)
    assert not release.is_alive() and not cancel.is_alive()
    assert o.injector.typed == []
    assert o.overlay.hidden
    o.transcriber = FakeTranscriber()
    o.on_press()
    o.on_release()
    assert o.injector.typed == ["bonjour ceci est un test"]


def test_disabled_preview_does_not_decode_unfinished_speech():
    o = make_orch()
    o.live_preview = False
    o.audio._buf = np.ones(16000, dtype=np.float32)
    o._tick_partial()
    assert o.overlay.texts == []


def test_decode_error_cleans_up_and_allows_next_dictation():
    o = make_orch()
    o.partial_interval_sec = 60
    o.on_press()
    o.audio._buf = np.full(8000, .5, dtype=np.float32)
    o._next_preview = 0
    o._tick_partial()
    o.transcriber.transcribe = lambda _: (_ for _ in ()).throw(RuntimeError("decode failed"))
    with pytest.raises(RuntimeError, match="decode failed"):
        o.on_release()
    assert o.overlay.hidden
    assert not o.audio.started
    assert o._preview_audio is None
    o.transcriber = FakeTranscriber()
    o.on_press()
    o.on_release()
    assert len(o.injector.typed) == 1


def test_partial_failure_stops_capture_without_waiting_for_key_release():
    o = make_orch()
    o.audio._buf = np.ones(16000, dtype=np.float32)
    stopped = threading.Event()
    calls = []
    def decode(samples):
        calls.append(len(samples))
        raise RuntimeError("worker failed")
    o.transcriber.transcribe = decode
    o.overlay.hide = stopped.set
    o.on_press()
    try:
        assert stopped.wait(5)
        assert not o.audio.started and not o._capturing
        assert calls == [16000] and not o.injector.typed
        o.on_release()
        o.transcriber = FakeTranscriber()
        o.on_press()
        o.on_release()
        assert len(o.injector.typed) == 1
    finally:
        o.cancel()


# ── Découpage sur fin de phrase (horodatages des tokens) ──────────────────────

from wisper.dictation.orchestrator.tokens._between import _between

SPEECH = [(" Bonjour", .2, .3), (" à", .6, .1), (" tous", .8, .3), (".", 1.1, .1),
          (" Je", 2.0, .2), (" dicte", 2.3, .3), (" un", 2.7, .1), (" texte", 2.9, .3), (".", 3.2, .1)]


class Timeline:
    """Audio whose samples hold their own time, so the fake engine knows the window."""
    def __init__(self, seconds):
        self.buf = (np.arange(int(16000 * seconds)) / 16000).astype(np.float32)
        self.heard = len(self.buf)
    def start(self): pass
    def snapshot(self, start=0): return self.buf[start:self.heard]
    def stop(self, start=0): return self.buf[start:self.heard]


class TimedEngine:
    def __init__(self, words): self.words = words
    def transcribe_timed(self, samples, sample_rate=16000):
        if samples.size < sample_rate // 2:
            return []
        start = float(samples[0]); end = start + samples.size / sample_rate
        heard = [(w, t - start, d) for w, t, d in self.words if start <= t + 1e-6 and t + d <= end + 1e-6]
        if heard:  # like the model, a window opens with a capital
            heard[0] = (" " + heard[0][0][1:].capitalize(),) + heard[0][1:]
        return heard
    def transcribe(self, samples, sample_rate=16000):
        return "".join(w for w, *_ in self.transcribe_timed(samples, sample_rate)).strip()


def make_timed_orch(words=SPEECH, seconds=3.5, **kw):
    o = Orchestrator(audio=Timeline(seconds), transcriber=TimedEngine(words), overlay=FakeOverlay(),
                     injector=FakeInjector(), partial_interval_sec=0.05, **kw)
    o._capturing = True
    return o


def tick_at(o, seconds):
    o.audio.heard = int(16000 * seconds)
    o._next_preview = 0.0
    o._tick_partial()


def test_sentence_is_committed_once_two_decodes_agree_and_the_next_has_begun():
    o = make_timed_orch()
    tick_at(o, 3.0)
    assert o._committed == "" and o._offset == 0  # a single decode is not enough
    tick_at(o, 3.5)
    assert o._committed == "Bonjour à tous."
    assert 1.2 * 16000 <= o._offset <= 1.9 * 16000  # in the silence, before "Je"
    assert o.overlay.texts[-1] == "Bonjour à tous. Je dicte un texte."
    o.on_release()
    assert o.injector.typed == ["Bonjour à tous. Je dicte un texte."]


def test_period_at_the_edge_of_the_window_is_not_a_sentence_end():
    o = make_timed_orch()
    for seconds in (1.5, 1.7, 1.9):
        tick_at(o, seconds)
    assert o._committed == "" and o._offset == 0


def test_remainder_too_short_to_decode_is_not_cut_off():
    o = make_timed_orch([(" Oui", .2, .3), (".", .5, .1), (" Je", .9, .2)], seconds=1.2)
    tick_at(o, 1.15)
    tick_at(o, 1.2)  # "Je" has started, but only 0.6 s would remain after the cut
    assert o._offset == 0


def test_cut_keeps_clear_of_the_next_word():
    assert _between((".", 1.1, .1), (" Je", 2.0, .2)) == pytest.approx(1.6)
    assert _between((".", 1.1, .1), (" Je", 1.25, .2)) == pytest.approx(1.15)


def test_sentence_without_an_end_is_cut_between_words_preferably_at_a_comma():
    words = [(" a", .2, .2), (" b,", .6, .2)] + [(f" w{i}", 1.2 + .4 * i, .2) for i in range(10)]
    o = make_timed_orch(words, seconds=5.0, max_chunk_sec=4.0)
    tick_at(o, 5.0)
    assert o._committed == "A b,"
    assert o._offset == 16000  # between "b," (ends 0.8 s) and "w0" (1.2 s)
    o.on_release()
    assert o.injector.typed == ["A b, " + " ".join(f"w{i}" for i in range(10))]  # not "A b, W0"


def test_window_of_silence_then_a_new_sentence_drops_only_the_silence():
    words = [(" Alors", 11.6, .3), (" on", 12.0, .1), (" déménage", 12.2, .4)]
    o = make_timed_orch(words, seconds=14.0, max_chunk_sec=12.0)
    tick_at(o, 12.0)
    assert o._offset == 0  # the window is not too long yet
    tick_at(o, 14.0)
    assert o._committed == "" and o._offset == int(11.1 * 16000)
    o.on_release()
    assert o.injector.typed == ["Alors on déménage"]


def test_empty_timed_decode_never_drops_speech():
    class Flaky(TimedEngine):  # Parakeet int8 sometimes hears nothing in a window of real speech
        def transcribe_timed(self, samples, sample_rate=16000): return []
        def transcribe(self, samples, sample_rate=16000): return "texte sauvé"
    o = make_timed_orch([], seconds=6.0, max_chunk_sec=4.0)
    o.transcriber = Flaky([])
    tick_at(o, 6.0)
    assert o._timed  # only this tick falls back to the pause split, which decodes the chunk alone
    assert o._committed == "texte sauvé" and 0 < o._offset < 6 * 16000


def test_empty_decode_waits_then_cuts_within_what_was_heard():
    words = [(" a", .2, .2), (" b,", .6, .2)] + [(f" w{i}", 1.2 + .4 * i, .2) for i in range(10)]
    o = make_timed_orch(words, seconds=6.0, max_chunk_sec=4.0)
    tick_at(o, 3.9)
    good = o.transcriber.transcribe_timed
    o.transcriber.transcribe_timed = lambda samples, sample_rate=16000: []
    tick_at(o, 4.0)
    assert o._offset == 0 and o.overlay.texts[-1] == "A b, w0 w1 w2 w3 w4 w5 w6"  # nothing acted on
    tick_at(o, 5.0)
    assert o._committed == "A b," and o._offset == 16000  # cut from the 3.9 s decode
    o.transcriber.transcribe_timed = good
    o.on_release()
    assert o.injector.typed == ["A b, " + " ".join(f"w{i}" for i in range(10))]


def test_release_decodes_only_what_the_last_preview_was_unsure_of():
    o = make_timed_orch()
    tick_at(o, 3.5)  # one preview, nothing committed yet
    sizes, plain = [], o.transcriber.transcribe
    o.transcriber.transcribe = lambda samples, sample_rate=16000: sizes.append(samples.size) or plain(samples)
    o.on_release()
    assert o.injector.typed == ["Bonjour à tous. Je dicte un texte."]
    assert len(sizes) == 1 and abs(sizes[0] - 1.3 * 16000) <= 1  # from just before "dicte", not the whole 3.5 s


def test_release_keeps_the_preview_when_the_last_decode_hears_nothing():
    o = make_timed_orch()
    tick_at(o, 3.0)
    o.transcriber.transcribe = lambda samples, sample_rate=16000: ""
    o.on_release()
    assert o.injector.typed == ["Bonjour à tous. Je dicte un"]


def test_long_silence_after_a_sentence_keeps_it_whole_and_stays_bounded():
    o = make_timed_orch(SPEECH[:4], seconds=30.0, max_chunk_sec=12.0)
    seconds = 1.5
    while seconds < 30:
        tick_at(o, seconds)
        assert o._committed in ("", "Bonjour à tous.")  # never chopped between words
        assert (o.audio.heard - o._offset) / 16000 <= 12.8
        seconds += .7
    assert o._committed == "Bonjour à tous."


def test_silence_after_a_sentence_is_dropped_but_not_after_an_unfinished_one():
    o = make_timed_orch(SPEECH[:4], seconds=4.0)
    tick_at(o, 3.5)
    tick_at(o, 4.0)  # 2.8 s of silence after the period, in both decodes
    assert o._committed == "Bonjour à tous." and o._offset == 3 * 16000
    late_period = SPEECH[:3] + [(".", 3.8, .1)]  # the model's period lands at the end of the window
    o = make_timed_orch(late_period, seconds=4.0)
    tick_at(o, 3.95)
    tick_at(o, 4.0)
    assert o._committed == "Bonjour à tous." and o._offset == 3 * 16000
    o = make_timed_orch(SPEECH[:3], seconds=4.0)  # "Bonjour à tous", still thinking
    tick_at(o, 3.5)
    tick_at(o, 4.0)
    assert o._committed == "" and o._offset == 0


def test_engine_without_timestamps_falls_back_to_pauses():
    o = make_rt_orch()
    o.transcriber.transcribe_timed = lambda samples, sample_rate=16000: None  # Cohere
    o._timed = True  # what on_press finds on the model process
    o._tick_partial()
    assert o._timed is False
    assert o._committed == "bonjour tout le monde"


def test_misheard_wake_word_reaches_launcher_as_nova():
    calls = []
    o = make_rt_orch(text="Noval, lance Spotify.", app_callback=calls.append)
    o.on_press()
    o.on_release()
    assert calls == ["Nova, lance Spotify."] and not o.injector.typed
