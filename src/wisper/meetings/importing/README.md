# meetings/importing — transcript imports and audio/video decoding

Local transcript imports and bounded audio/video decoding into meeting WAV lots.

- `constants.py` — accepted text and media suffixes, file dialog types, text size limit and timestamp pattern.
- `import_meeting.py` — imports a transcript or media file into a new meeting folder, published only when complete.
- `_check_cancel.py` — raises when the import was cancelled.
- `_seconds.py` — converts a subtitle timestamp to seconds.
- `_read_text.py` — reads a transcript file (DOCX, UTF-8 or UTF-16) within the size limit.
- `_named_text.py` — splits a leading `Name:` from a text line.
- `_subtitles.py` — yields timed passages from VTT or SRT text.
- `_paragraphs.py` — yields passages from plain or Word transcript paragraphs.
- `_transcript.py` — fills a meeting document from a transcript file.
- `_media.py` — decodes an audio/video file into 16 kHz mono WAV lots with a disk-space check.
