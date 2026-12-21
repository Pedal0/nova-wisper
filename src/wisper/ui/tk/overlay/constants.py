_CHROMA = "#010102"
_CHROMA_RGB = (1, 1, 2)
_TEXT_COLOR = "#f3f4f8"
_COLORS = {"listening": "#bcd9ea", "preview": "#bcd9ea", "processing": "#d0c4e8",
           "final": "#d3d8e8", "inserting": "#c4dfd9", "inserted": "#c4dfd9", "status": "#bbc4d5"}
_LABELS = {"listening": "Écoute", "preview": "Aperçu provisoire", "processing": "Traitement",
           "final": "Texte final", "inserting": "Insertion", "inserted": "Terminé", "status": "Nova"}
_PLACEHOLDERS = {"listening": "Je vous écoute…", "processing": "Finalisation de la dictée…"}
_BAR_W, _BAR_G, _BAR_N = 3, 3, 5
_PAD = 12
_FINAL_WAIT_MS, _INSERT_WAIT_MS, _DONE_WAIT_MS = 400, 280, 1100
_FRAME_SEC = 1 / 60
_ENTER_SEC, _EXIT_SEC = 0.28, 0.18
_TEXT_SEC = 0.18
_ANIM_FRAMES = 28             # pre-generated frames: drop → pill
_AMBIENT_FRAMES = 32          # one slow circuit, pre-rendered; no PIL work per tick
_BAR_FREQS  = [1.00, 1.35, 0.75, 1.60, 0.90]
_BAR_PHASES = [0.00, 0.52, 1.15, 1.87, 2.44]
