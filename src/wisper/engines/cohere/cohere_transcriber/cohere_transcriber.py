from wisper.engines.cohere.cohere_transcriber._run import _run
from wisper.engines.cohere.cohere_transcriber.init import __init__
from wisper.engines.cohere.cohere_transcriber.load import load
from wisper.engines.cohere.cohere_transcriber.loaded import loaded
from wisper.engines.cohere.cohere_transcriber.transcribe import transcribe
from wisper.engines.cohere.cohere_transcriber.transcribe_timed import transcribe_timed
from wisper.engines.cohere.cohere_transcriber.unload import unload


class CohereTranscriber:
    """Transcribe 2 / Nano, using only local weights and native Transformers code."""

    backend = "cohere"

    __init__ = __init__
    loaded = property(loaded)
    load = load
    unload = unload
    transcribe = transcribe
    transcribe_timed = transcribe_timed
    _run = _run
