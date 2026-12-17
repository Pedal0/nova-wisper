import re

from wisper.meetings.importing._check_cancel import _check_cancel
from wisper.meetings.importing._named_text import _named_text
from wisper.meetings.importing._seconds import _seconds
from wisper.meetings.importing.constants import STAMP


def _paragraphs(text, cancel):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    start, name, words = None, None, []
    index = 0
    while index < len(lines):
        _check_cancel(cancel)
        line = lines[index]
        match = re.fullmatch(rf"(.{{1,100}}?)\s+({STAMP})", line)
        # Teams Word exports may put the name and timestamp in separate paragraphs.
        if not match and index + 1 < len(lines) and len(line) <= 100 and re.fullmatch(STAMP, lines[index + 1]):
            match = re.fullmatch(rf"(.+?)\s+({STAMP})", line + " " + lines[index + 1])
            index += 1
        speaker, content = _named_text(line)
        if match or speaker:
            if words:
                yield start, start, name, "\n".join(words)
            start, name, words = (_seconds(match[2]), match[1], []) if match else (None, speaker, [content])
        else:
            words.append(line)
        index += 1
    if words:
        yield start, start, name, "\n".join(words)
