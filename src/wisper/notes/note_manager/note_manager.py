from wisper.notes.note_manager.init import __init__
from wisper.notes.note_manager.storage._load import _load
from wisper.notes.note_manager.storage._save import _save
from wisper.notes.note_manager.storage._save_edit import _save_edit
from wisper.notes.note_manager.storage._delete import _delete
from wisper.notes.note_manager.api.on_note import on_note
from wisper.notes.note_manager.api.open_window import open_window
from wisper.notes.note_manager.api.edit import edit
from wisper.notes.note_manager.api.delete import delete
from wisper.notes.note_manager.api.public_items import public_items
from wisper.notes.note_manager.window._open_or_refresh import _open_or_refresh
from wisper.notes.note_manager.window._build_window import _build_window
from wisper.notes.note_manager.window._refresh_list import _refresh_list
from wisper.notes.note_manager.window._note_row import _note_row
from wisper.notes.note_manager.window._render_read_mode import _render_read_mode
from wisper.notes.note_manager.window._start_edit import _start_edit
from wisper.notes.note_manager.window._copy import _copy


class NoteManager:
    """
    Voice-captured note storage (JSON) with a Toplevel notepad UI.

    Thread contract
    ---------------
    ``on_note()`` and ``open_window()`` are safe to call from any thread.
    All tkinter work is marshalled onto the main thread via the
    ``schedule_ui`` callable supplied at construction.
    """

    __init__ = __init__
    _load = _load
    _save = _save
    _save_edit = _save_edit
    _delete = _delete
    on_note = on_note
    open_window = open_window
    edit = edit
    delete = delete
    public_items = public_items
    _open_or_refresh = _open_or_refresh
    _build_window = _build_window
    _refresh_list = _refresh_list
    _note_row = _note_row
    _render_read_mode = _render_read_mode
    _start_edit = _start_edit
    _copy = _copy
