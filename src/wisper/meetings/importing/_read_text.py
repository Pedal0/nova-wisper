import xml.etree.ElementTree as ET
import zipfile

from wisper.meetings.importing.constants import TEXT_LIMIT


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
