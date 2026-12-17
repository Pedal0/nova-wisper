def check_api_url(base_url: str) -> None:
    """An API that receives a key: http(s), no credentials or parameters in the URL, HTTPS unless on this PC."""
    from urllib.parse import urlsplit
    url = urlsplit(base_url)
    if url.scheme not in ("http", "https") or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError("URL API invalide (http/https, sans identifiants ni paramètres)")
    if url.scheme == "http" and url.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Utiliser HTTPS pour une API distante")
