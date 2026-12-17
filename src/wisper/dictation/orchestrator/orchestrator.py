from wisper.dictation.orchestrator.capture._join_partial import _join_partial
from wisper.dictation.orchestrator.capture._partial_loop import _partial_loop
from wisper.dictation.orchestrator.capture.cancel import cancel
from wisper.dictation.orchestrator.capture.on_press import on_press
from wisper.dictation.orchestrator.capture.on_release import on_release
from wisper.dictation.orchestrator.chunking._completed_phrase import _completed_phrase
from wisper.dictation.orchestrator.chunking._quietest_split import _quietest_split
from wisper.dictation.orchestrator.chunking._sentence_cut import _sentence_cut
from wisper.dictation.orchestrator.chunking._settle import _settle
from wisper.dictation.orchestrator.chunking._tick_partial import _tick_partial
from wisper.dictation.orchestrator.chunking._tick_sentences import _tick_sentences
from wisper.dictation.orchestrator.chunking._word_gap_cut import _word_gap_cut
from wisper.dictation.orchestrator.init import __init__
from wisper.dictation.orchestrator.routing._route import _route
from wisper.dictation.orchestrator.text._commit import _commit
from wisper.dictation.orchestrator.text._commit_chunk import _commit_chunk
from wisper.dictation.orchestrator.text._continued import _continued
from wisper.dictation.orchestrator.text._decode import _decode
from wisper.dictation.orchestrator.text._preview import _preview


class Orchestrator:
    """State machine: IDLE → CAPTURE → FINALISE → INJECT → IDLE."""

    __init__ = __init__
    on_press = on_press
    _partial_loop = _partial_loop
    _tick_partial = _tick_partial
    _tick_sentences = _tick_sentences
    _sentence_cut = _sentence_cut
    _word_gap_cut = _word_gap_cut
    _completed_phrase = _completed_phrase
    _decode = _decode
    _commit_chunk = _commit_chunk
    _commit = _commit
    _preview = _preview
    _settle = _settle
    _continued = _continued
    _quietest_split = _quietest_split
    on_release = on_release
    _join_partial = _join_partial
    cancel = cancel
    _route = _route
