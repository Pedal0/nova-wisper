def _translation_parts(text, limit=12000):
    """Keep document separators and bracketed text intact; only transcripts carry source IDs."""
    while len(text) > limit:
        boundary = text.rfind("\n", 0, limit + 1)
        if boundary <= 0:
            boundary = text.rfind(" ", 0, limit + 1)
        if boundary <= 0:
            boundary = limit
        end = boundary
        while end < len(text) and text[end].isspace():
            end += 1
        yield text[:boundary], text[boundary:end]
        text = text[end:]
    if text:
        yield text, ""
