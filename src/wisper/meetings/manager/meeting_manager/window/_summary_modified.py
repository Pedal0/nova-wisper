def _summary_modified(self, event=None):
    if self.summary.edit_modified() and self.selected:
        self._summary_dirty = True
        self.summary.edit_modified(False)
