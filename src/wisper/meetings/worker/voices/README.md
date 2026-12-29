# meetings/worker/voices — meeting speakers from voices, and echo

Turns the diarizer's anonymous channels into the meeting's speakers by comparing voice prints, and detects echo.

- `diarize_chunk.py` — finds the speaker turns of one 10 s file.
- `channel_turns.py` — turns the activity of each channel into speaker turns.
- `spans.py` — start and end of each run in a mask.
- `voice_print.py` — the voice print of someone speaking alone.
- `voice_for.py` — the meeting speaker of a turn; finds a second person sharing a channel.
- `link_voices.py` — joins two speakers of the meeting that sound the same.
- `recognize.py` — names a speaker after a remembered voice.
- `new_speaker.py` — adds a numbered speaker to the meeting.
- `add_print.py` — adds an extract to a speaker's voice print.
- `likeness.py` — how much a voice print sounds like a speaker.
- `unnamed.py` — whether a speaker still has its number for a name.
- `give_passages.py` — moves the passages of a time span to another speaker.
- `turn_for.py` — the turn of the voice speaking most of a time span.
- `echo_pair.py` — tests whether two segments are the same speech picked up twice.
- `flag_echoes.py` — marks microphone segments that duplicate system audio.
