import re

# The wake word "Nova" as the speech models actually write it. They do not know
# the word and bend it: "Noval", "Novah", "Nauva", "Nowa", "No va", "Nôva"...
# Only close variants count, so ordinary words keep dictating: "Nous",
# "Novembre", "Nora", "Novel", "Novateur" and "novas" never match.
_WAKE = r"(?:n(?:o|ô|au)[vw](?:a|à|â)(?:h|t|l)?|no[\s-]+va)"

# Matches "nova note [optional content]" as the entire transcription.
# "note?" makes the trailing 'e' optional to catch ASR misrecognitions like
# "Nova Not" instead of "Nova note".  "s?" additionally accepts "notes".
# Examples that match:
#   "nova note buy milk"       → group(1) = "buy milk"   (save + open)
#   "Nova note, call dentist"  → group(1) = "call dentist"
#   "Nova Not buy milk"        → group(1) = "buy milk"   (ASR variant)
#   "nova notes"               → group(1) = None          (open notepad only)
#   "nova note"                → group(1) = None
# "nova notebook" does NOT match ("book" cannot follow without a space/comma).
_NOTE_RE = re.compile(
    rf"^{_WAKE}[,\s]*note?s?(?:[,\s]+(.+))?$",
    re.IGNORECASE | re.DOTALL,
)

# Matches any utterance that begins with the word "nova" — used to route
# voice commands to the app launcher when the note trigger didn't fire.
# Examples: "nova open discord", "nova ferme chrome", "nova launch spotify"
_NOVA_PREFIX_RE = re.compile(rf"^{_WAKE}\b", re.IGNORECASE)

_SENTENCE_END = (".", "?", "!", "…")
_CLAUSE_END = (",", ";", ":")
_MIN_REST_SEC = 1.0      # audio kept after a cut: shorter remainders decode badly
_STABLE_TAIL_SEC = 2.0   # forced cuts stay out of the still-changing end of the window
