from __future__ import annotations


def transcript_text(data: dict) -> str:
    rows = []
    for segment in data["segments"]:
        if not segment["text"].strip() or segment.get("duplicate_of") or segment.get("done") is False:
            continue
        name = data["speakers"][segment["speaker"]]["name"]
        when = "Sans horodatage" if segment.get("untimed") else f'{segment["start"]:.1f}s'
        rows.append(f'[{segment["id"]}] {when} {name}: {segment["text"]}')
    return "\n".join(rows)
