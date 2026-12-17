from pathlib import Path


def _serve(connection, config, root):
    from wisper.shared.setup_logging import setup_logging
    from wisper.engines.create_transcriber import create_transcriber
    # Own file: two processes cannot share one RotatingFileHandler on Windows.
    setup_logging(config.log_level, path=Path(root) / "nova-engine.log")
    try:
        engine = create_transcriber(config, root)
        connection.send((True, engine.backend))
        while True:
            method, samples, rate = connection.recv()
            try:
                if method == "transcribe_timed":
                    # None: this engine (Cohere) has no token timestamps.
                    timed = getattr(engine, "transcribe_timed", None)
                    result = timed(samples, rate) if timed else None
                else:
                    result = engine.transcribe(samples, rate)
                connection.send((True, result))
            except Exception as exc:
                connection.send((False, str(exc)))
    except (EOFError, BrokenPipeError):
        pass  # parent closed the pipe or died: exit and free the model
    except Exception as exc:
        try:
            connection.send((False, str(exc)))
        except (EOFError, BrokenPipeError):
            pass
    finally:
        connection.close()
