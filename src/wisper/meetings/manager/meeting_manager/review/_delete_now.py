from wisper.meetings.store.delete_meeting import delete_meeting


def _delete_now(self, folder):
    try:
        delete_meeting(folder)
    except OSError as exc:
        self._error(exc)
        return
    if self.active_folder == folder:
        self.active_folder = None
    if self.selected == folder:
        self.selected = None
        self._summary_dirty = False
        self.segments.delete(*self.segments.get_children())
        self.summary.delete("1.0", "end")
        self.summary.edit_modified(False)
    self._refresh_list()
