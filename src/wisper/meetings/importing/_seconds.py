def _seconds(value):
    parts = value.replace(",", ".").split(":")
    if float(parts[-1]) >= 60 or (len(parts) == 3 and int(parts[-2]) >= 60):
        raise ValueError("Horodatage invalide : " + value)
    return sum(float(part) * 60**index for index, part in enumerate(reversed(parts)))
