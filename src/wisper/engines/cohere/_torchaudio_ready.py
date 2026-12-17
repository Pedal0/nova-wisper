def _torchaudio_ready() -> bool:
    try:
        from torchaudio.functional import forced_align  # noqa: F401  (Cohere word alignment)
        return True
    except Exception:  # missing, or its DLLs do not load in this bundle
        return False
