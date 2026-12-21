def close(self):
    """Called from the shutdown worker, before destroying the Tk event loop."""
    self._closing.set()
    self.cancel.set()
    if self.job_cancel:
        self.job_cancel.set()
    with self._jobs_lock:
        jobs = list(self._jobs)
    for job in jobs:
        job.join()
    if self.probe:
        self.probe.stop()
    if self.recorder:
        self.recorder.stop()
    self.resources(False)
