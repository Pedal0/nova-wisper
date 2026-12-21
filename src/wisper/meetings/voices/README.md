# meetings/voices — speaker voice prints and profile registry

Speaker voice prints: normalizing, matching and the saved profile registry.

- `normalized.py` — validates a voice vector and scales it to unit length.
- `match_voice.py` — finds the saved profile closest to a voice vector.
- `enrollment_vectors.py` — builds the reference vector of a speaker from reliable segments.
- `voice_profiles/` — the VoiceProfiles registry stored in voices.json.
