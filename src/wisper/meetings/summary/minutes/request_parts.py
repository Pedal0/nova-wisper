from __future__ import annotations


def request_parts(text: str, limit: int = 12000) -> list[str]:
    parts, current = [], ""
    for line in text.splitlines():
        # Long edited paragraphs still fit in a request and keep their source ID.
        prefix = line[:line.find("]") + 1] + " " if line.startswith("[") else ""
        while len(line) > limit:
            if current:
                parts.append(current)
                current = ""
            parts.append(line[:limit])
            line = prefix + line[limit:]
        if current and len(current) + len(line) + 1 > limit:
            parts.append(current)
            current = ""
        current += ("\n" if current else "") + line
    if current:
        parts.append(current)
    return parts
