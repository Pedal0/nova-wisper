from wisper.engines.parakeet.transcriber._build import _build
from wisper.engines.parakeet.transcriber._result import _result
from wisper.engines.parakeet.transcriber.init import __init__
from wisper.engines.parakeet.transcriber.load import load
from wisper.engines.parakeet.transcriber.loaded import loaded
from wisper.engines.parakeet.transcriber.transcribe import transcribe
from wisper.engines.parakeet.transcriber.transcribe_timed import transcribe_timed
from wisper.engines.parakeet.transcriber.unload import unload


class Transcriber:
    """Wraps sherpa-onnx + Parakeet-TDT.

    load()/unload() let the caller free the model's VRAM/RAM (~600MB on the
    default checkpoint) when Nova is paused, and rebuild it on resume without
    creating a new Transcriber.
    """

    backend = "parakeet"

    __init__ = __init__
    loaded = property(loaded)
    load = load
    unload = unload
    _build = staticmethod(_build)
    _result = _result
    transcribe = transcribe
    transcribe_timed = transcribe_timed
