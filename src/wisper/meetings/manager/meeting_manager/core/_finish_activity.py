def _finish_activity(self):
    self.busy = bool(self.recorder or self.stopping or self.transcribing or self.importing or self.summary_folder)
    if not self.recorder and not self.stopping and not self.transcribing:
        self.resources(False)
    self._refresh_list()
    self._refresh_selected()
    self.on_change()
