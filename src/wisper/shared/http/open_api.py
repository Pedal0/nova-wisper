def open_api(request, timeout: float):
    """Open a request that carries an API key. A redirect is refused: urllib would send the key to the new host."""
    import urllib.request

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    return urllib.request.build_opener(NoRedirect).open(request, timeout=timeout)
