def redirect_channels(data: dict, old: str, new: str) -> None:
    """The diarizer channels of a speaker follow it into the one it was merged with."""
    for channels in data.get("channels", {}).values():
        for channel in channels.values():
            channel["speakers"] = list(dict.fromkeys(new if key == old else key for key in channel["speakers"]))
            for odd in channel["odd"]:
                odd["speaker"] = new if odd["speaker"] == old else odd["speaker"]
