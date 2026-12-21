def _publish(self, open_=False):
    """Sends the Rune window what changed; the transcript and the summary text only when they did."""
    if not self.publish or not self.win:
        return
    def first(tree):
        return tree.selected[0] if tree.selected else None
    state = {
        "recording": self.recording, "busy": self.busy, "probing": self.probe is not None,
        "status": self.status.get(), "summary_status": self.summary_status.get(),
        "levels": {source: meter.get("value", 0) for source, meter in self.meters.items()},
        "items": [{"id": iid, "title": values[0], "state": values[1]} for iid, values in self.list.rows.items()],
        "selected": first(self.list), "segment": first(self.segments), "tab": self.book.tab,
        "summary_rev": self.summary.rev, "readonly": self.summary.readonly,
        # A copy: dialogs change in place (the preflight's levels), and the change must show as one.
        "dialog": dict(self._dialogs[-1][0]) if self._dialogs else None,  # the newest on top, as a stack
        "import_types": self._import_types,
    }
    message = dict(state, open=open_)
    if open_ or self._sent[0] != self.segments.version:
        message["segments"] = [{"id": iid, "when": values[0], "speaker": values[1], "text": values[2]}
                               for iid, values in self.segments.rows.items()]
    if open_ or self._sent[1] != self.summary.rev:
        message["summary"] = self.summary.text
    if not open_ and state == self._published and len(message) == len(state) + 1:
        return
    self._published, self._sent = state, (self.segments.version, self.summary.rev)
    self.publish(message)
