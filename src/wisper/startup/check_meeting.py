import logging
import multiprocessing as mp

logger = logging.getLogger(__name__)


def check_meeting(path, root, cfg, instance) -> int:
    from wisper.meetings.store.read_meeting import read_meeting
    from wisper.meetings.worker.run_meeting import run_meeting
    context = mp.get_context("spawn")
    process = context.Process(target=run_meeting, args=(path.resolve(), root, cfg, context.Event()))
    process.start()
    process.join()
    state = read_meeting(path / "meeting.json")["state"]
    logger.info("Meeting check: %s", state)
    instance.close()
    return 0 if process.exitcode == 0 and state == "ready" else 1
