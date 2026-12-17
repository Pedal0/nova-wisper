import json
from datetime import datetime

from wisper.notes.note_manager.note_manager import NoteManager
from wisper.notes.stamp import stamp


def manager(tmp_path, published):
    return NoteManager(lambda fn: fn(), tmp_path / "notes.json", publish=lambda items, open_: published.append((items, open_)))


def test_on_note_publishes_open_newest_first(tmp_path):
    published = []
    notes = manager(tmp_path, published)
    notes.on_note("première")
    notes.on_note("seconde")
    items, open_ = published[-1]
    assert open_ is True
    assert [i["text"] for i in items] == ["seconde", "première"]
    assert set(items[0]) == {"id", "text", "stamp"}


def test_edit_and_delete_publish_closed_and_persist(tmp_path):
    published = []
    notes = manager(tmp_path, published)
    notes.on_note("à corriger")
    note_id = published[-1][0][0]["id"]
    notes.edit(note_id, "corrigée")
    assert published[-1][1] is False and published[-1][0][0]["text"] == "corrigée"
    notes.delete(note_id)
    assert published[-1] == ([], False)
    assert json.loads((tmp_path / "notes.json").read_text(encoding="utf-8")) == []


def test_stamp_labels_today_yesterday_and_older():
    now = datetime(2026, 12, 9, 18, 0)
    assert stamp("2026-12-09T17:05:00", now) == "Aujourd’hui, 17:05"
    assert stamp("2026-12-08T09:12:00", now) == "Hier, 09:12"
    assert stamp("2026-08-03T08:00:00", now) == "3 août, 08:00"
    assert stamp("2025-12-24T20:30:00", now) == "24 déc. 2025, 20:30"


def test_publish_note_without_created_at(tmp_path):
    (tmp_path / "notes.json").write_text(json.dumps([{"id": "old", "text": "ancienne"}]), encoding="utf-8")
    published = []
    manager(tmp_path, published).open_window()
    assert published[-1] == ([{"id": "old", "text": "ancienne", "stamp": ""}], True)
