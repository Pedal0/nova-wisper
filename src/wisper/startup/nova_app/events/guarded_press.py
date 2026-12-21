def guarded_press(self) -> None:
    # Never queue a press behind a model switch: its release may have already arrived.
    if not self.resource_lock.acquire(blocking=False):
        return
    try:
        if self.listening and not self.paused and not self.meeting_active and not self.quitting:
            self.transcriber.resume()
            self.orch.on_press()
    finally:
        self.resource_lock.release()
