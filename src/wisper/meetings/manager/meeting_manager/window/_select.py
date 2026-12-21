def _select(self, event=None):
    selected = self.list.selection()
    if not selected:
        return
    folder = self._folders[selected[0]]
    if self.selected != folder:
        if self._summary_dirty:
            self._save_summary()
        self.selected, self._mtime = folder, None
    self._refresh_selected()
