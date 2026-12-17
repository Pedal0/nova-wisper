from wisper.meetings.store.local_audio import local_audio


def _listen(self):
    try:
        data, segment = self._selected_segment()
        if not segment.get("file"):
            raise ValueError("Ce passage provient d’une transcription importée, sans audio associé.")
        path = local_audio(self.selected, segment["file"])
        start, end = segment["audio_start"], segment["audio_end"]
        def play():
            import sounddevice as sd
            from wisper.meetings.worker.audio.read_audio import read_audio
            samples, rate = read_audio(path, start, end)
            sd.play(samples, rate, blocking=True)
        self._background(play)
    except (ValueError, OSError) as exc:
        self._error(exc)
