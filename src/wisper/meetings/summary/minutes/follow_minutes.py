from wisper.meetings.summary.constants import FRENCH_LABELS
from wisper.meetings.summary.minutes.generate_minutes import generate_minutes
from wisper.meetings.summary.render.minutes_text import minutes_text


def follow_minutes(folder, config, key, cancel, progress, approve):
    """Prepare confirmed sections alongside ASR, then only summarize the remaining tail."""
    from wisper.meetings.store.read_json import read_json
    from wisper.meetings.store.read_meeting import read_meeting
    from wisper.shared.files.write_json import write_json
    path = folder / "minutes-cache.json"
    cache = read_json(path) if path.exists() else {"version": 1, "entries": {}}
    stamp = None
    while not cancel.is_set():
        current_stamp = (folder / "meeting.json").stat().st_mtime_ns
        if stamp == current_stamp:
            cancel.wait(.5)
            continue
        stamp = current_stamp
        data = read_meeting(folder / "meeting.json")
        if data.get("transcription_state", data["state"]) in ("cancelled", "error"):
            raise InterruptedError("CR suspendu : reprendre la transcription. Les sections résumées sont conservées.")
        final = data["state"] == "ready"
        result = generate_minutes(data, config, key, cancel, progress, approve, cache=cache,
                                  checkpoint=lambda value: write_json(path, value), partial=not final)
        if result is not None:
            draft = result.get("labels", FRENCH_LABELS)["draft"] + "\n\n" + minutes_text(data, result)
            if cache.get("draft_text") != draft:
                cache["draft_text"] = draft
                write_json(path, cache)
        if final:
            return result
        progress("CR provisoire enregistré · en attente de la prochaine tranche de 2 minutes" if result else
                 "CR en continu · en attente de 2 minutes transcrites")
        cancel.wait(.5)
    raise InterruptedError("Génération annulée ; les sections résumées sont conservées.")
