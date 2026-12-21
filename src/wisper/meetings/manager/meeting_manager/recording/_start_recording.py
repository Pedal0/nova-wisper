from wisper.meetings.capture.meeting_recorder.meeting_recorder import MeetingRecorder
from wisper.meetings.store.create_meeting import create_meeting


def _start_recording(self, title, microphone, output, live_minutes=False):
    if self.busy or self._closing.is_set():
        return
    self.save_pending()
    self.busy = True
    self._open()
    self.status.set("Préparation de l’enregistrement…")
    def job():
        try:
            self.resources(True)
            folder = create_meeting(self.directory(), title)
            recorder = MeetingRecorder(folder, microphone, output)
            recorder.start()
            self.active_folder, self.recorder = folder, recorder
        except Exception:
            self.resources(False)
            raise
        return folder, recorder
    def done(result):
        self.active_folder, self.recorder = result
        self._refresh_list()
        self.list.selection_set(self.active_folder.name)
        self.selected, self._mtime = self.active_folder, None
        self._launch(self.active_folder, acquired=True, live=True)
        if live_minutes:
            self._generate()
        self.on_change()
    def failed(exc):
        self.busy = False
        self.resources(False)
        self._refresh_list()
        self._error(exc)
    self._background(job, done, failed)
