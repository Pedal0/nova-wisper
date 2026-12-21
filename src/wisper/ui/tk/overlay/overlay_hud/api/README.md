# ui/tk/overlay/overlay_hud/api — public OverlayHUD methods, any thread

Public methods of `OverlayHUD`, called from any thread.

- `start.py` — blocks on the tkinter mainloop.
- `show.py` — shows the capsule.
- `hide.py` — hides the capsule.
- `update.py` — sets the live preview text.
- `processing.py` — switches to the processing stage.
- `final.py` — shows the final text.
- `inserting.py` — switches to the inserting stage.
- `inserted.py` — switches to the done stage.
- `flash.py` — shows a transient status message.
- `schedule.py` — runs a function on the Tk thread.
- `close.py` — destroys the window.
