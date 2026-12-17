"""Local transcript imports and bounded audio/video decoding into meeting WAV lots."""
from __future__ import annotations

import html
from pathlib import Path
import re
import shutil
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile

from wisper.meetings.capture.track_writer.track_writer import TrackWriter
from wisper.meetings.store.create_meeting import create_meeting
from wisper.meetings.store.read_json import read_json
from wisper.shared.files.write_json import write_json


TEXT_FORMATS = {".vtt", ".srt", ".txt", ".docx"}
MEDIA_FORMATS = {".wav", ".mp3", ".m4a", ".mp4", ".flac", ".ogg", ".wma", ".webm", ".mkv"}
FILE_TYPES = [("Réunions", " ".join("*" + suffix for suffix in sorted(TEXT_FORMATS | MEDIA_FORMATS))),
              ("Transcriptions Teams / texte", "*.vtt *.docx *.srt *.txt"),
              ("Audio / vidéo", " ".join("*" + suffix for suffix in sorted(MEDIA_FORMATS)))]
TEXT_LIMIT = 32 * 1024**2
STAMP = r"(?:\d+:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"


def _check_cancel(cancel):
    if cancel.is_set():
        raise InterruptedError("Import annulé. Le fichier d’origine est conservé.")


def _seconds(value):
    parts = value.replace(",", ".").split(":")
    if float(parts[-1]) >= 60 or (len(parts) == 3 and int(parts[-2]) >= 60):
        raise ValueError("Horodatage invalide : " + value)
    return sum(float(part) * 60**index for index, part in enumerate(reversed(parts)))


def _read_text(source):
    if source.suffix.lower() == ".docx":
        try:
            with zipfile.ZipFile(source) as archive:
                info = archive.getinfo("word/document.xml")
                if info.file_size > TEXT_LIMIT:
                    raise ValueError("Le texte du document dépasse 32 Mio.")
                xml = archive.read(info)
                # Word never writes a DTD; one here can only declare entities (expansion bombs, external files).
                if b"<!DOCTYPE" in xml.replace(b"\x00", b"").upper():  # also UTF-16/32, which expat accepts
                    raise ValueError("Document DOCX refusé : déclaration DTD interdite.")
                document = ET.fromstring(xml)
            ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            return "\n".join("".join(node.text or "" if node.tag == ns + "t" else "\n" if node.tag == ns + "br" else "\t"
                                    for node in paragraph.iter() if node.tag in (ns + "t", ns + "br", ns + "tab"))
                             for paragraph in document.iter(ns + "p"))
        except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
            raise ValueError("Document DOCX illisible ou incomplet.") from exc
    with source.open("rb") as stream:
        raw = stream.read(TEXT_LIMIT + 1)
    if len(raw) > TEXT_LIMIT:
        raise ValueError("La transcription dépasse 32 Mio.")
    try:
        return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    except UnicodeError as exc:
        raise ValueError("Enregistrer la transcription au format UTF-8 ou UTF-16.") from exc


def _named_text(text):
    match = re.match(r"^([^:\n]{1,100}):\s+(.+)$", text, re.DOTALL)
    return match.groups() if match else (None, text)


def _subtitles(text, cancel):
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        _check_cancel(cancel)
        if re.match(r"^(WEBVTT|NOTE|STYLE|REGION)(?:\s|$)", block):
            continue
        lines = block.splitlines()
        index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        match = re.fullmatch(rf"({STAMP})\s+-->\s+({STAMP})(?:\s+.*)?", lines[index].strip()) if index is not None else None
        if not match:
            raise ValueError("Sous-titres invalides : un passage n’a pas d’horodatage lisible.")
        start, end = map(_seconds, match.groups())
        if end < start:
            raise ValueError("Sous-titres invalides : la fin précède le début.")
        body = "\n".join(lines[index + 1:])
        # Keep each named voice, including captions containing multiple voice tags.
        parts = re.split(r"<v(?:\.[^\s>]+)*\s+([^>]+)>", body)
        for position in range(0, len(parts), 2):
            clean = html.unescape(re.sub(r"<[^>]+>", "", parts[position])).strip()
            name, clean = (html.unescape(parts[position - 1]), clean) if position else _named_text(clean)
            if clean:
                yield start, end, name, clean


def _paragraphs(text, cancel):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    start, name, words = None, None, []
    index = 0
    while index < len(lines):
        _check_cancel(cancel)
        line = lines[index]
        match = re.fullmatch(rf"(.{{1,100}}?)\s+({STAMP})", line)
        # Teams Word exports may put the name and timestamp in separate paragraphs.
        if not match and index + 1 < len(lines) and len(line) <= 100 and re.fullmatch(STAMP, lines[index + 1]):
            match = re.fullmatch(rf"(.+?)\s+({STAMP})", line + " " + lines[index + 1])
            index += 1
        speaker, content = _named_text(line)
        if match or speaker:
            if words:
                yield start, start, name, "\n".join(words)
            start, name, words = (_seconds(match[2]), match[1], []) if match else (None, speaker, [content])
        else:
            words.append(line)
        index += 1
    if words:
        yield start, start, name, "\n".join(words)


def _transcript(source, data, cancel):
    text = _read_text(source)
    passages = _subtitles(text, cancel) if source.suffix.lower() in (".vtt", ".srt") else _paragraphs(text, cancel)
    speakers = {}
    for start, end, name, text in passages:
        name = (name or "Intervenant non précisé").strip()
        key = speakers.setdefault(name, "speaker_" + str(len(speakers) + 1))
        data["speakers"].setdefault(key, {"name": name, "embeddings": []})
        data["segments"].append({"id": f"import_{len(data['segments']) + 1:06d}", "source": "transcript",
                                 "speaker": key, "text": text, "done": True, "untimed": start is None,
                                 "start": start or 0, "end": end or 0})
    if not data["segments"]:
        raise ValueError("La transcription ne contient aucun passage de texte.")
    data["duration"] = max(s["end"] for s in data["segments"])
    data.update(state="ready", transcription_state="ready", processed_until=data["duration"],
                progress="Transcription importée · ouvrir Compte rendu puis Générer…")


def _media(source, folder, data, cancel, progress):
    try:
        import av
    except ImportError as exc:
        raise RuntimeError("Le décodeur audio/vidéo manque. Installer les dépendances meetings (PyAV).") from exc
    track = {"source": "system", "device": "Fichier importé", "rate": 16000, "channels": 1, "chunks": []}
    data["tracks"] = [track]
    def check_space():
        if shutil.disk_usage(folder).free < 64 * 1024**2:
            raise OSError("Espace disque insuffisant pour importer la réunion.")
    # Staging is unpublished: save its manifest once, after the entire import succeeds.
    writer = TrackWriter(folder, track, check_space)
    frames, reported = 0, 0.0
    def append(frame):
        nonlocal frames, reported
        _check_cancel(cancel)
        pcm = frame.to_ndarray().astype("<i2", copy=False).tobytes()
        writer.append(pcm, frames / 16000)
        frames += len(pcm) // 2
        if time.monotonic() - reported >= .25:
            reported = time.monotonic()
            progress(f"Import audio · {frames / 16000:.0f} s décodées")
    try:
        with av.open(str(source), options={"protocol_whitelist": "file"}) as container:
            if not container.streams.audio:
                raise ValueError("Ce fichier ne contient aucune piste audio.")
            stream = container.streams.audio[0]
            stream.codec_context.thread_count = 1
            duration = float(stream.duration * stream.time_base) if stream.duration is not None else (container.duration or 0) / av.time_base
            if shutil.disk_usage(folder).free < duration * 32000 + 128 * 1024**2:
                raise OSError("Espace disque insuffisant pour l’audio décodé de cette réunion.")
            resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
            for frame in container.decode(stream):
                _check_cancel(cancel)
                for converted in resampler.resample(frame):
                    append(converted)
            for converted in resampler.resample(None):
                append(converted)
    finally:
        writer.close()
    if not frames:
        raise ValueError("La piste audio est vide.")
    data.update(state="recorded", duration=frames / 16000, progress="Audio importé · préparation de la transcription locale")


def import_meeting(source: Path, directory: Path, cancel, progress=lambda value: None) -> Path:
    source = source.resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in TEXT_FORMATS | MEDIA_FORMATS:
        raise ValueError("Choisir une transcription VTT, DOCX, SRT, TXT ou un fichier audio/vidéo pris en charge.")
    _check_cancel(cancel)
    directory.mkdir(parents=True, exist_ok=True)
    # Publish only a complete import; cancelled/failed staging cannot look like a full meeting.
    with tempfile.TemporaryDirectory(prefix=".import-", dir=directory) as staging:
        folder = create_meeting(Path(staging), source.stem)
        data = read_json(folder / "meeting.json")
        data.update(state="importing", imported_from=source.name, meeting_date=None)
        progress("Lecture de la transcription…" if source.suffix.lower() in TEXT_FORMATS else "Décodage audio local…")
        if source.suffix.lower() in TEXT_FORMATS:
            _transcript(source, data, cancel)
        else:
            _media(source, folder, data, cancel, progress)
        _check_cancel(cancel)
        write_json(folder / "meeting.json", data)
        destination = directory / folder.name
        folder.rename(destination)
    return destination
