import re


def unnamed(speaker: dict) -> bool:
    """Still "Intervenant 3": nobody, neither the user nor a remembered voice, has named it."""
    return re.fullmatch(r"Intervenant \d+", speaker["name"]) is not None
