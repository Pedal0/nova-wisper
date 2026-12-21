# ui/tk/overlay/overlay_hud/stages — OverlayHUD dictation stages on the Tk thread

Methods of `OverlayHUD` that run on the Tk thread to move through the dictation stages.

- `_on_show.py` — prepares and shows the capsule.
- `_on_hide.py` — starts the exit animation.
- `_cancel_pending.py` — cancels the flash and stage timers.
- `_is_current.py` — tells whether a callback is still current.
- `_set_mode.py` — sets the label and the wave color.
- `_on_update.py` — applies a preview text.
- `_on_processing.py` — enters the processing stage.
- `_on_final.py` — paces the final text after processing.
- `_present_final.py` — shows the final text.
- `_request_insertion.py` — records that insertion started.
- `_maybe_insert.py` — enters the inserting stage once the final text was readable.
- `_finish_insertion.py` — records that insertion finished.
- `_maybe_complete.py` — enters the done stage then hides.
- `_stage_later.py` — schedules a stage callback.
