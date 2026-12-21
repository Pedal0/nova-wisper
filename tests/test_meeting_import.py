import json
import threading
import wave
import zipfile

import numpy as np
import pytest

from wisper.config.config import Config
from wisper.meetings.importing.import_meeting import import_meeting
from wisper.meetings.store.read_meeting import read_meeting
from wisper.meetings.summary.minutes.generate_minutes import generate_minutes
from wisper.meetings.summary.minutes.transcript_text import transcript_text
from wisper.meetings.summary.render.minutes_text import minutes_text


def imported(source, tmp_path, **kwargs):
    folder = import_meeting(source, tmp_path / "meetings", threading.Event(), **kwargs)
    return folder, read_meeting(folder / "meeting.json")


def test_teams_vtt_keeps_voices_times_and_can_generate_minutes(tmp_path, monkeypatch):
    source = tmp_path / "Comité.vtt"
    source.write_text("WEBVTT\n\nNOTE metadata\nignored\n\ncue-id\n"
                      "01:02:03.400 --> 01:02:08.600 align:start\n<v Alice>Bob prépare le document &amp; le budget.</v>\n\n"
                      "01:02:09.000 --> 01:02:12.000\n<v Bob>D’accord.</v><v Alice>Merci.</v>\n", encoding="utf-8-sig")
    original = source.read_bytes()
    folder, data = imported(source, tmp_path)
    assert data["state"] == "ready" and not data["tracks"]
    assert data["segments"][0]["start"] == 3723.4 and data["duration"] == 3732
    assert [data["speakers"][s["speaker"]]["name"] for s in data["segments"]] == ["Alice", "Bob", "Alice"]
    assert data["segments"][0]["text"] == "Bob prépare le document & le budget."
    assert all(s["done"] for s in data["segments"])
    assert len({s["id"] for s in data["segments"]}) == 3
    assert source.read_bytes() == original
    approved = []
    def request(config, key, payload):
        assert payload in approved
        body = json.loads(payload)
        assert body["date"] is None  # Import date must not become the meeting date.
        assert "Bob" in body["participants"].values()
        return {"summary": "Préparation du document", "context": "Comité", "decisions": [],
                "actions": [{"task": "Préparer le document", "owners": [data["segments"][1]["speaker"]],
                             "sources": [data["segments"][0]["id"]], "due": None}]}
    monkeypatch.setattr("wisper.meetings.summary.minutes.generate_minutes._request", request)
    minutes = generate_minutes(data, Config(summary_base_url="http://localhost:8000/v1", summary_model="test"),
                               "", threading.Event(), approve=lambda payload: approved.append(payload) or True)
    assert "Bob" in minutes_text(data, minutes) and "Date non précisée" in minutes_text(data, minutes)
    assert not list(folder.glob("*.wav"))


def test_docx_teams_paragraphs_and_utf16_plain_text(tmp_path):
    source = tmp_path / "teams.docx"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                         '<w:body><w:p><w:r><w:t>Alice</w:t><w:tab/><w:t>0:03</w:t></w:r></w:p>'
                         '<w:p><w:r><w:t>Le projet est validé.</w:t></w:r></w:p>'
                         '<w:p><w:r><w:t>Bob</w:t></w:r></w:p><w:p><w:r><w:t>1:20</w:t></w:r></w:p>'
                         '<w:p><w:r><w:t>Je prépare la note.</w:t><w:br/><w:t>Pour vendredi.</w:t></w:r></w:p>'
                         '</w:body></w:document>')
    _, data = imported(source, tmp_path)
    assert [s["start"] for s in data["segments"]] == [3, 80]
    assert [v["name"] for v in data["speakers"].values()] == ["Alice", "Bob"]
    assert data["segments"][1]["text"] == "Je prépare la note.\nPour vendredi."
    source = tmp_path / "notes.txt"
    source.write_text("Alice: Un texte sans horodatage.\nSuite du passage.\nBob: Bien reçu.", encoding="utf-16")
    _, data = imported(source, tmp_path)
    assert all(s["untimed"] for s in data["segments"])
    assert "Sans horodatage Alice:" in transcript_text(data)
    assert "0.0s" not in transcript_text(data)


def test_srt_multiline_and_empty_captions(tmp_path):
    source = tmp_path / "meeting.srt"
    source.write_text("1\n00:00:00,500 --> 00:00:02,000\nAlice: Bonjour\nà tous.\n\n"
                      "2\n00:00:03,000 --> 00:00:04,000\n\n"
                      "3\n00:00:05,000 --> 00:00:07,000\n<b>Merci.</b>\n", encoding="utf-8")
    _, data = imported(source, tmp_path)
    assert len(data["segments"]) == 2
    assert data["segments"][0]["text"] == "Bonjour\nà tous."
    assert data["segments"][1]["text"] == "Merci."


@pytest.mark.parametrize("name, content", [("empty.txt", b" \n"), ("broken.docx", b"bad zip"),
                                         ("bad.vtt", b"WEBVTT\n\n00:01.000 --> 00:00.000\nwrong"),
                                         ("bad.srt", b"not captions"), ("unsupported.pdf", b"pdf")])
def test_failed_import_never_publishes_partial_meeting(tmp_path, name, content):
    source = tmp_path / name
    source.write_bytes(content)
    with pytest.raises(ValueError):
        imported(source, tmp_path)
    assert not list((tmp_path / "meetings").glob("*"))
    assert source.read_bytes() == content


@pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
def test_docx_with_entities_is_refused_before_parsing(tmp_path, encoding):
    source = tmp_path / "bomb.docx"
    bomb = ('<?xml version="1.0"?><!DOCTYPE w [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p><w:r><w:t>&b;</w:t></w:r></w:p></w:body></w:document>')
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/document.xml", bomb.replace('version="1.0"?', f'version="1.0" encoding="{encoding}"?').encode(encoding))
    with pytest.raises(ValueError, match="DTD"):
        imported(source, tmp_path)
    assert not list((tmp_path / "meetings").glob("*"))


def test_docx_expanded_text_limit(tmp_path, monkeypatch):
    source = tmp_path / "huge.docx"
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", "x" * 1000)
    monkeypatch.setattr("wisper.meetings.importing._read_text.TEXT_LIMIT", 100)
    with pytest.raises(ValueError, match="32 Mio"):
        imported(source, tmp_path)


def test_audio_is_streamed_into_complete_lots_and_source_is_untouched(tmp_path, monkeypatch):
    source = tmp_path / "long.wav"
    block = np.tile(np.array([12000, -4000], dtype="<i2"), 48000).tobytes()
    with wave.open(str(source), "wb") as wav:
        wav.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
        for _ in range(123):
            wav.writeframesraw(block)
    size = source.stat().st_size
    from wisper.meetings.capture.track_writer.track_writer import TrackWriter
    sizes = []
    class BoundedWriter(TrackWriter):
        def append(self, pcm, start):
            sizes.append(len(pcm))
            return super().append(pcm, start)
    monkeypatch.setattr("wisper.meetings.importing._media.TrackWriter", BoundedWriter)
    folder, data = imported(source, tmp_path)
    assert data["state"] == "recorded" and data["duration"] == 123
    track = data["tracks"][0]
    assert len(track["chunks"]) == 13 and max(sizes) <= 16000 * 2
    assert sum(c["frames"] for c in track["chunks"]) == 123 * 16000
    assert all(c["closed"] for c in track["chunks"])
    with wave.open(str(folder / track["chunks"][-1]["file"]), "rb") as wav:
        assert (wav.getnframes(), wav.getframerate(), wav.getnchannels()) == (48000, 16000, 1)
        assert np.any(np.frombuffer(wav.readframes(1000), dtype="<i2"))
    assert source.stat().st_size == size


def test_real_mp4_audio_decode_and_cancel_cleanup(tmp_path):
    import av
    source = tmp_path / "teams.mp4"
    with av.open(str(source), "w") as container:
        stream = container.add_stream("aac", rate=48000)
        stream.layout = "mono"
        for index in range(100):
            frame = av.AudioFrame.from_ndarray(np.full((1, 4800), .2, dtype=np.float32), format="fltp", layout="mono")
            frame.sample_rate, frame.pts = 48000, index * 4800
            for packet in stream.encode(frame):
                container.mux(packet)
        for packet in stream.encode(None):
            container.mux(packet)
    folder, data = imported(source, tmp_path)
    assert 10 <= data["duration"] < 10.1
    assert sum(c["frames"] for c in data["tracks"][0]["chunks"]) >= 160000
    cancel = threading.Event()
    def progress(value):
        if "décodées" in value:
            cancel.set()
    with pytest.raises(InterruptedError):
        import_meeting(source, tmp_path / "meetings", cancel, progress)
    assert list((tmp_path / "meetings").iterdir()) == [folder]
    assert source.exists()


def test_video_without_audio_is_rejected(tmp_path):
    import av
    source = tmp_path / "silent.mp4"
    with av.open(str(source), "w") as container:
        stream = container.add_stream("mpeg4", rate=1)
        stream.width = stream.height = 16
        frame = av.VideoFrame.from_ndarray(np.zeros((16, 16, 3), dtype=np.uint8), format="rgb24")
        for packet in list(stream.encode(frame)) + list(stream.encode(None)):
            container.mux(packet)
    with pytest.raises(ValueError, match="aucune piste audio"):
        imported(source, tmp_path)
    assert not list((tmp_path / "meetings").iterdir())
