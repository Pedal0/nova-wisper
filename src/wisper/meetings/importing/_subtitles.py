import html
import re

from wisper.meetings.importing._check_cancel import _check_cancel
from wisper.meetings.importing._named_text import _named_text
from wisper.meetings.importing._seconds import _seconds
from wisper.meetings.importing.constants import STAMP


def _subtitles(text, cancel):
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        _check_cancel(cancel)
        if re.match(r"^(WEBVTT|NOTE|STYLE|REGION)(?:\s|$)", block):
            continue
        lines = block.splitlines()
        index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        match = re.fullmatch(rf"({STAMP})\s+-->\s+({STAMP})(?:\s+.*)?", lines[index].strip()) if index is not None else None
        if not match:
            raise ValueError("Sous-titres invalides : un passage n’a pas d’horodatage lisible.")
        start, end = map(_seconds, match.groups())
        if end < start:
            raise ValueError("Sous-titres invalides : la fin précède le début.")
        body = "\n".join(lines[index + 1:])
        # Keep each named voice, including captions containing multiple voice tags.
        parts = re.split(r"<v(?:\.[^\s>]+)*\s+([^>]+)>", body)
        for position in range(0, len(parts), 2):
            clean = html.unescape(re.sub(r"<[^>]+>", "", parts[position])).strip()
            name, clean = (html.unescape(parts[position - 1]), clean) if position else _named_text(clean)
            if clean:
                yield start, end, name, clean
