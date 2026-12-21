# ui/tk/overlay — the tkinter dictation capsule

The dictation capsule: pre-rendered frames, colors and the `OverlayHUD` class.

- `constants.py` — colors, labels, sizes, timings and frame counts.
- `_screen_bottom_center.py` — capsule position above the taskbar.
- `_lerp_color.py` — interpolates two RGB colors.
- `_reduced_motion.py` — reads the Windows animation setting.
- `_pill_layers.py` — draws the Tk capsule and the halo image.
- `_composite.py` — composites an image onto the chroma background.
- `_make_morph_frames.py` — pre-renders the drop to capsule frames.
- `_make_ambient_frames.py` — pre-renders the slow ambient glow circuit.
- `overlay_hud/` — the `OverlayHUD` class and its methods.
