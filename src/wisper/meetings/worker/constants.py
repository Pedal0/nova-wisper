# Voice prints of 1.5 s of clean speech, cosine. On a real call, an extract scores above .62 against its own voice
# 19 times in 20, and below .38 against any other 99 times in 100; two extracts of two people never passed .44.
OWN_VOICE = .45  # below, an extract is not the voice expected: a laugh, an echo, or someone else
SAME_EXTRACT = .5  # two odd extracts this alike are one more person
SAME_VOICE = .55  # two speakers this alike, on two extracts each at least, are one person
SHORTEST_PRINT = 1.5  # seconds
_SENTENCE_END = (".", "?", "!", "…")
WINDOW = 25.0  # longest passage decoded at once
PAUSE = 2.0  # silence that closes a passage: its last sentence is then complete
