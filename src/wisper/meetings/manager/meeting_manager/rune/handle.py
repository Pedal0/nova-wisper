def handle(self, event):
    """A Rune window event, on the Tk thread. Buttons reach the same entry points, gates included, as tkinter's."""
    kind = event.get("e")
    if kind == "meeting.select" and self.list.exists(event.get("id")):
        self.list.selection_set(event["id"])
        self._select()
    elif kind == "meeting.segment":
        self.segments.selection_set(event.get("id"))
    elif kind == "meeting.tab":
        self.book.select(1 if event.get("index") == 1 else 0)
    elif kind == "meeting.summary":
        if self.selected and event.get("id") == self.selected.name and not self.summary.readonly:
            self.summary.typed(event.get("text", ""))
            self._summary_modified()
    elif kind == "meeting.dialog":
        self._answer(event.get("id"), event.get("answer") or {})
    elif kind == "meeting.import" and event.get("path"):
        self._import(event["path"])
    elif kind == "meeting.export" and event.get("path"):
        self._export(event["path"])
    elif kind == "meeting.action":
        actions = {"record": lambda: self._stop_recording() if self.recording else self._preflight(),
                   "import": self._import, "delete": self._delete, "resume": self._resume, "cancel": self._cancel,
                   "listen": self._listen, "edit": self._edit, "name": self._name_speaker, "generate": self._generate,
                   "save_summary": self._save_summary, "copy": self._copy, "export": self._export,
                   "translate": self._translate, "hide": self._hide}
        action = actions.get(event.get("id"))
        if action:
            action()
    self._publish()
