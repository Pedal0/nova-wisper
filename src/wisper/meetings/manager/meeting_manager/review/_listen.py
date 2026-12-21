def _listen(self):
    try:
        data, segment = self._selected_segment()
        if not segment.get("file"):
            raise ValueError("Ce passage provient d’une transcription importée, sans audio associé.")
        folder = self.selected
        track = next(t for t in data["tracks"] if t["source"] == segment["source"])
        def play():
            import sounddevice as sd
            from wisper.meetings.worker.audio.audio_window import audio_window
            # A passage can run over several 10 s files.
            sd.play(audio_window(folder, track, segment["start"], segment["end"]), 16000, blocking=True)
        self._background(play)
    except (ValueError, OSError) as exc:
        self._error(exc)
