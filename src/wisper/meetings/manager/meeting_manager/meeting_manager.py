from wisper.meetings.manager.meeting_manager.init import __init__
from wisper.meetings.manager.meeting_manager.core.directory import directory
from wisper.meetings.manager.meeting_manager.core.recording import recording
from wisper.meetings.manager.meeting_manager.core._error import _error
from wisper.meetings.manager.meeting_manager.rune._ask import _ask
from wisper.meetings.manager.meeting_manager.rune._answer import _answer
from wisper.meetings.manager.meeting_manager.rune._dismiss import _dismiss
from wisper.meetings.manager.meeting_manager.window._parent import _parent
from wisper.meetings.manager.meeting_manager.window._attach import _attach
from wisper.meetings.manager.meeting_manager.rune._publish import _publish
from wisper.meetings.manager.meeting_manager.rune.handle import handle
from wisper.meetings.manager.meeting_manager.core._background import _background
from wisper.meetings.manager.meeting_manager.window.open_window import open_window
from wisper.meetings.manager.meeting_manager.window.toggle_recording import toggle_recording
from wisper.meetings.manager.meeting_manager.window._open import _open
from wisper.meetings.manager.meeting_manager.window._summary_modified import _summary_modified
from wisper.meetings.manager.meeting_manager.window._hide import _hide
from wisper.meetings.manager.meeting_manager.window._refresh_list import _refresh_list
from wisper.meetings.manager.meeting_manager.window._select import _select
from wisper.meetings.manager.meeting_manager.window._refresh_selected import _refresh_selected
from wisper.meetings.manager.meeting_manager.recording._import import _import
from wisper.meetings.manager.meeting_manager.rune._preflight_rune import _preflight_rune
from wisper.meetings.manager.meeting_manager.recording._preflight import _preflight
from wisper.meetings.manager.meeting_manager.recording._start_recording import _start_recording
from wisper.meetings.manager.meeting_manager.core._finish_activity import _finish_activity
from wisper.meetings.manager.meeting_manager.recording._stop_recording import _stop_recording
from wisper.meetings.manager.meeting_manager.recording._resume import _resume
from wisper.meetings.manager.meeting_manager.recording._launch import _launch
from wisper.meetings.manager.meeting_manager.recording._cancel import _cancel
from wisper.meetings.manager.meeting_manager.core._tick import _tick
from wisper.meetings.manager.meeting_manager.review._selected_segment import _selected_segment
from wisper.meetings.manager.meeting_manager.review._editable import _editable
from wisper.meetings.manager.meeting_manager.review._listen import _listen
from wisper.meetings.manager.meeting_manager.review._edit import _edit
from wisper.meetings.manager.meeting_manager.rune._edit_rune import _edit_rune
from wisper.meetings.manager.meeting_manager.rune._name_rune import _name_rune
from wisper.meetings.manager.meeting_manager.review._name_speaker import _name_speaker
from wisper.meetings.manager.meeting_manager.minutes._generate import _generate
from wisper.meetings.manager.meeting_manager.minutes._generate_from import _generate_from
from wisper.meetings.manager.meeting_manager.minutes._approve_minutes import _approve_minutes
from wisper.meetings.manager.meeting_manager.translation._translate import _translate
from wisper.meetings.manager.meeting_manager.rune._translate_rune import _translate_rune
from wisper.meetings.manager.meeting_manager.translation._start_translation import _start_translation
from wisper.meetings.manager.meeting_manager.rune._show_translation_rune import _show_translation_rune
from wisper.meetings.manager.meeting_manager.translation._show_translation import _show_translation
from wisper.meetings.manager.meeting_manager.minutes._save_summary import _save_summary
from wisper.meetings.manager.meeting_manager.core.save_pending import save_pending
from wisper.meetings.manager.meeting_manager.minutes._copy import _copy
from wisper.meetings.manager.meeting_manager.minutes._export import _export
from wisper.meetings.manager.meeting_manager.review._delete import _delete
from wisper.meetings.manager.meeting_manager.review._delete_now import _delete_now
from wisper.meetings.manager.meeting_manager.core.close import close


class MeetingManager:
    __init__ = __init__
    directory = directory
    recording = property(recording)
    _error = _error
    _ask = _ask
    _answer = _answer
    _dismiss = _dismiss
    _parent = _parent
    _attach = _attach
    _publish = _publish
    handle = handle
    _background = _background
    open_window = open_window
    toggle_recording = toggle_recording
    _open = _open
    _summary_modified = _summary_modified
    _hide = _hide
    _refresh_list = _refresh_list
    _select = _select
    _refresh_selected = _refresh_selected
    _import = _import
    _preflight_rune = _preflight_rune
    _preflight = _preflight
    _start_recording = _start_recording
    _finish_activity = _finish_activity
    _stop_recording = _stop_recording
    _resume = _resume
    _launch = _launch
    _cancel = _cancel
    _tick = _tick
    _selected_segment = _selected_segment
    _editable = _editable
    _listen = _listen
    _edit = _edit
    _edit_rune = _edit_rune
    _name_rune = _name_rune
    _name_speaker = _name_speaker
    _generate = _generate
    _generate_from = _generate_from
    _approve_minutes = _approve_minutes
    _translate = _translate
    _translate_rune = _translate_rune
    _start_translation = _start_translation
    _show_translation_rune = _show_translation_rune
    _show_translation = _show_translation
    _save_summary = _save_summary
    save_pending = save_pending
    _copy = _copy
    _export = _export
    _delete = _delete
    _delete_now = _delete_now
    close = close
