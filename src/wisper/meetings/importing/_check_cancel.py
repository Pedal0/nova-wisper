def _check_cancel(cancel):
    if cancel.is_set():
        raise InterruptedError("Import annulé. Le fichier d’origine est conservé.")
