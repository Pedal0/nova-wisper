MEMORY = "voices.pt"  # in the meeting folder
FRAME = 160  # samples in one activity frame: 10 ms at 16 kHz
LOOKAHEAD = 5  # 80 ms steps read past the file, so its last words are heard in context
# Smaller than the checkpoint's own streaming sizes (264, 222): a third less CPU for the same voices, with 10 s files.
FIFO, UPDATE_PERIOD = 40, 120
