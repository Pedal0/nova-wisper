from wisper.engines.model_process._load import _load
from wisper.engines.model_process._receive import _receive
from wisper.engines.model_process._request import _request
from wisper.engines.model_process.init import __init__
from wisper.engines.model_process.load import load
from wisper.engines.model_process.loaded import loaded
from wisper.engines.model_process.preload import preload
from wisper.engines.model_process.resume import resume
from wisper.engines.model_process.transcribe import transcribe
from wisper.engines.model_process.transcribe_timed import transcribe_timed
from wisper.engines.model_process.unload import unload


class ModelProcess:
    """Same interface as the in-process transcribers: load, unload, transcribe, backend."""

    __init__ = __init__
    loaded = property(loaded)
    _receive = _receive
    resume = resume
    preload = preload
    load = load
    _load = _load
    transcribe = transcribe
    transcribe_timed = transcribe_timed
    _request = _request
    unload = unload
