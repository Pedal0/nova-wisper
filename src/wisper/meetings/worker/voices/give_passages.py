def give_passages(data: dict, source: str, old: str, new: str, start: float, end: float) -> None:
    """Passages and turns of `old` mostly inside [start, end] go to `new`, except those the user corrected."""
    for item in data["segments"] + data.get("turns", []):
        inside = min(end, item["end"]) - max(start, item["start"])
        if item["source"] == source and item["speaker"] == old and not item.get("history") \
                and inside > (item["end"] - item["start"]) / 2:
            item["speaker"] = new
