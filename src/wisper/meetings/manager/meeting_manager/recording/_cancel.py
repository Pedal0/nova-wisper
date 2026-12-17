def _cancel(self):
    self.cancel.set()
    if self.job_cancel:
        self.job_cancel.set()
    self.status.set("Annulation demandée ; les fichiers enregistrés sont conservés.")
