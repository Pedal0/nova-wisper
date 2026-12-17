from __future__ import annotations


def continues(prior: dict | None, segment: dict) -> bool:
    """The same voice goes on across a 10 s file boundary, or one the diarization lost there ("unknown").

    Text never leaves a named voice for a segment that cannot take that voice (mixed speech).
    A prior corrected by the user since (its text no longer ends with the sentence) stays as it is.
    """
    return (prior is not None and prior.get("tail_start") is not None and abs(prior["end"] - segment["start"]) < .05
            and segment["audio_start"] < .05 and segment["end"] - prior["tail_start"] <= 25
            and prior["text"].endswith(prior["tail_text"])
            and (segment["speaker"] == prior["speaker"] or segment["speaker"] == "unknown"
                 and (prior["speaker"] == "unknown" or not segment.get("overlap"))))
