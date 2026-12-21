import multiprocessing as mp
import time

from wisper.meetings.store.read_meeting import read_meeting
from wisper.shared.files.write_json import write_json


def _launch(self, folder, acquired=False, live=False):
    from wisper.meetings.worker.run_meeting import run_meeting
    self.save_pending()
    self.busy = True
    self.transcribing = True
    self.active_folder = folder
    self.status.set("Préparation du traitement local…")
    context = mp.get_context("spawn")
    cancel = self.job_cancel = context.Event()
    config = self.get_config()
    def watch():
        process = None
        try:
            if not acquired:
                self.resources(True)
            if self._closing.is_set():
                return folder
            process = context.Process(target=run_meeting, args=(folder, self.root, config, cancel, live))
            process.start()
            self.process = process
            cancelled_at = None
            while process.is_alive():
                process.join(.25)
                if cancel.is_set():
                    cancelled_at = cancelled_at or time.monotonic()
                    if time.monotonic() - cancelled_at > 3:
                        process.terminate()
                        process.join()
            data = read_meeting(folder / "meeting.json")
            if cancel.is_set() or process.exitcode != 0 or data.get("transcription_state", data["state"]) == "processing":
                data["state"] = "cancelled" if cancel.is_set() else "error"
                data["transcription_state"] = data["state"]
                data["error"] = "Traitement interrompu. Les passages terminés sont conservés ; reprendre est possible."
                write_json(folder / "meeting.json", data)
        except Exception as exc:
            data = read_meeting(folder / "meeting.json")
            data.update(state="error", transcription_state="error", error=str(exc))
            write_json(folder / "meeting.json", data)
            raise
        finally:
            if process and process.pid:
                if process.is_alive():
                    process.terminate()
                    process.join()
                process.close()
            self.process = None
        return folder
    def done(value):
        self.transcribing = False
        self._finish_activity()
    def failed(exc):
        self.transcribing = False
        self._finish_activity()
        self._error(exc)
    self._background(watch, done, failed)
