import re


def _named_text(text):
    match = re.match(r"^([^:\n]{1,100}):\s+(.+)$", text, re.DOTALL)
    return match.groups() if match else (None, text)
