import logging

logger = logging.getLogger(__name__)


def check_audio(path, transcriber) -> int:
    import wave
    import numpy as np
    try:
        with wave.open(str(path), "rb") as wav:
            if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (16000, 1, 2):
                raise ValueError("--check-audio needs a 16 kHz mono PCM16 WAV")
            samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
        text = transcriber.transcribe(samples)
        logger.info("Audio check (%s): %s", transcriber.backend, text)
        return 0
    except Exception:
        logger.exception("Audio check failed")
        return 1
    finally:
        transcriber.unload()
