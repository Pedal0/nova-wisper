from wisper.meetings.summary.constants import _DASH_RE


def _tidy(text):
    """Long dashes read as machine-written: a comma in a sentence, a hyphen in a range."""
    return _DASH_RE.sub(lambda m: ", " if m.group(0).strip() != m.group(0) else "-", text) if isinstance(text, str) else text
