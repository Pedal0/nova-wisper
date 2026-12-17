from __future__ import annotations

import re

from wisper.meetings.summary.minutes.request_parts import request_parts
from wisper.meetings.summary.minutes.transcript_text import transcript_text


def summary_sections(data: dict, partial: bool = False):
    """Stable two-minute sections keep new speech from invalidating earlier requests."""
    groups = {}
    for segment in sorted(data["segments"], key=lambda s: (s["start"], s["id"])):
        bucket = int(segment["start"] // 120)
        if partial and (bucket + 1) * 120 > data.get("processed_until", 0):
            continue
        if segment["text"].strip() and not segment.get("duplicate_of") and segment.get("done") is not False:
            groups.setdefault(bucket, []).append(segment)
    for group in groups.values():
        by_id = {s["id"]: s for s in group}
        for part in request_parts(transcript_text({**data, "segments": group})):
            ids = set(re.findall(r"^\[([^\]]+)\]", part, re.MULTILINE)) & by_id.keys()
            yield part, ids
