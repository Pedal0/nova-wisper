TEXT_FORMATS = {".vtt", ".srt", ".txt", ".docx"}
MEDIA_FORMATS = {".wav", ".mp3", ".m4a", ".mp4", ".flac", ".ogg", ".wma", ".webm", ".mkv"}
FILE_TYPES = [("Réunions", " ".join("*" + suffix for suffix in sorted(TEXT_FORMATS | MEDIA_FORMATS))),
              ("Transcriptions Teams / texte", "*.vtt *.docx *.srt *.txt"),
              ("Audio / vidéo", " ".join("*" + suffix for suffix in sorted(MEDIA_FORMATS)))]
TEXT_LIMIT = 32 * 1024**2
STAMP = r"(?:\d+:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"
