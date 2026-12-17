import logging
import argparse
import multiprocessing as mp
import sys
from pathlib import Path

from wisper.config.config import Config
from wisper.config.load_config import load_config
from wisper.shared.setup_logging import setup_logging
from wisper.engines.model_process.model_process import ModelProcess
from wisper.startup._root import _root
from wisper.startup.check_audio import check_audio
from wisper.startup.check_meeting import check_meeting
from wisper.startup.nova_app.nova_app import NovaApp

logger = logging.getLogger(__name__)


def main() -> int:
    mp.freeze_support()
    parser = argparse.ArgumentParser(description="Nova local dictation")
    checks = parser.add_mutually_exclusive_group()
    checks.add_argument("--check-audio", type=Path, help="Transcribe a local 16 kHz mono PCM16 WAV and exit (no microphone)")
    checks.add_argument("--check-meeting", type=Path, help="Process an existing local meeting folder and exit (no microphone)")
    args = parser.parse_args()
    root = _root()
    cfg_path = root / "config.yaml"
    try:
        setup_logging(path=root / "nova.log")
        cfg = load_config(cfg_path) if cfg_path.exists() else Config()
        logging.getLogger().setLevel(cfg.log_level)
        logger.info("Dictation configured: %s/%s (%s)", cfg.backend, cfg.cohere_model, cfg.device)
        transcriber = ModelProcess(cfg, root)
    except Exception as exc:
        logger.exception("Nova could not start")
        if getattr(sys, "frozen", False) and not args.check_audio and not args.check_meeting:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, str(exc), "Nova - startup error", 0x10)
        return 1
    if args.check_audio:
        return check_audio(args.check_audio, transcriber)
    # Only one owner may recover/write the user's meeting documents.
    from wisper.shared.acquire_instance import acquire_instance
    instance = acquire_instance()
    if instance is None:
        return 1 if args.check_meeting else 0
    if args.check_meeting:
        return check_meeting(args.check_meeting, root, cfg, instance)
    return NovaApp(cfg, cfg_path, root, transcriber, instance).run()
