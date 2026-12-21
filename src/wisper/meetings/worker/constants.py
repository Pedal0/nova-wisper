# A voice heard through a call or a room microphone scores only about 0.6-0.8 against itself.
SAME_VOICE = .65
# Below this, the voice is clearly someone else. In between, or when two speakers tie, the turn
# stays unattributed: a new speaker there would split one voice in two, and every later turn of
# that voice would then tie between its copies and spawn yet another one.
NEW_VOICE = .5
TIE_MARGIN = .05
_SENTENCE_END = (".", "?", "!", "…")
WINDOW = 25.0  # longest passage decoded at once
PAUSE = 2.0  # silence that closes a passage: its last sentence is then complete
