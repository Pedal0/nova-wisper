import threading


def _background(self, job, done=lambda value: None, failed=None, wait_on_close=True):
    def run():
        try:
            value = job()
            if not self._closing.is_set():
                self.schedule(lambda: None if self._closing.is_set() else done(value))
        except Exception as exc:
            if not self._closing.is_set():
                self.schedule(lambda error=exc: None if self._closing.is_set() else (failed or self._error)(error))
        finally:
            with self._jobs_lock:
                self._jobs.discard(threading.current_thread())
    thread = threading.Thread(target=run, daemon=True)
    with self._jobs_lock:
        if self._closing.is_set():
            return
        if wait_on_close:
            self._jobs.add(thread)
        thread.start()
