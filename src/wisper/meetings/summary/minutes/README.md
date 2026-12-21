# meetings/summary/minutes — building, validating and following minutes

Building, validating and following meeting minutes.

- `generate_minutes.py` — summarizes a meeting section by section, then merges the results.
- `follow_minutes.py` — prepares confirmed sections alongside ASR.
- `summary_sections.py` — yields stable two-minute sections of the transcript.
- `request_parts.py` — splits transcript text into bounded request parts.
- `transcript_text.py` — renders the transcript with segment ids.
- `validate_minutes.py` — checks an API answer against known segments and speakers.
- `_validate_language.py` — checks the language code and labels of an answer.
- `_tidy.py` — replaces long dashes in a string.
- `_tidy_minutes.py` — applies the dash cleanup to every text field of the minutes.
