import uuid, shutil
from pathlib import Path
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4

UPLOAD_DIR = Path("uploads/songs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_SIZE = 50 * 1024 * 1024  # 50 MB (MP4 usually badi hoti hai)

# extension -> mutagen parser
ALLOWED = {
    ".mp3": MP3,
    ".mp4": MP4,
    ".m4a": MP4,   # audio-only MP4
}

def save_audio(file) -> tuple[str, int]:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED:
        raise ValueError("Sirf MP3, MP4 ya M4A allowed hai")

    path = UPLOAD_DIR / f"{uuid.uuid4().hex}{ext}"   # original filename use nahi karte
    with path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    if path.stat().st_size > MAX_SIZE:
        path.unlink()
        raise ValueError("File 50MB se badi hai")

    try:
        duration = int(ALLOWED[ext](path).info.length)  # valid file check bhi ho gaya
    except Exception:
        path.unlink()
        raise ValueError("Corrupt ya invalid file")
    return str(path), duration