from __future__ import annotations



def _delete(self, note_id: str) -> None:
    previous = self._notes
    self._notes = [n for n in self._notes if n.get("id") != note_id]
    if not self._save():
        self._notes = previous
    self._refresh_list()
