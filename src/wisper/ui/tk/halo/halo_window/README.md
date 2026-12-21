# ui/tk/halo/halo_window — click-through Win32 layer below the Tk root

A non-activating, click-through Win32 layer kept below the Tk root: one file per method, attached in `halo_window.py`.

- `halo_window.py` — the class, assembling its methods.
- `init.py` — constructor creating the window and its bitmap.
- `update.py` — draws the pixels and positions the layer.
- `hide.py` — hides the layer.
- `close.py` — releases the Win32 objects.
