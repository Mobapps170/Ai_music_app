import io, uuid, shutil
from pathlib import Path
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4
from PIL import Image, ImageOps, UnidentifiedImageError

Image.MAX_IMAGE_PIXELS = 30_000_000

UPLOAD_DIR = Path("uploads/songs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_SIZE = 50 * 1024 * 1024  # 50 MB (MP4 usually badi hoti hai)

COVER_DIR = Path("uploads/covers")
COVER_DIR.mkdir(parents=True, exist_ok=True)
MAX_COVER_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}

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


def save_cover(file) -> str:
    data = file.file.read(MAX_COVER_SIZE + 1)
    if len(data) > MAX_COVER_SIZE:
        raise ValueError("Image 5MB se badi hai")
    if not data:
        raise ValueError("Valid image (JPG, PNG ya WEBP) upload karo")

    buf = io.BytesIO(data)
    try:
        with Image.open(buf) as probe:
            probe.verify()
            if probe.format not in ALLOWED_IMAGE_FORMATS:
                raise ValueError("Valid image (JPG, PNG ya WEBP) upload karo")
    except ValueError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, Exception):
        raise ValueError("Valid image (JPG, PNG ya WEBP) upload karo")

    buf.seek(0)
    try:
        with Image.open(buf) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode != "RGB":
                img = img.convert("RGB")
            img = ImageOps.fit(img, (800, 800), method=Image.Resampling.LANCZOS)
            path = COVER_DIR / f"{uuid.uuid4().hex}.jpg"
            img.save(path, format="JPEG", quality=85, optimize=True)
    except (Image.DecompressionBombError, OSError, Exception):
        raise ValueError("Valid image (JPG, PNG ya WEBP) upload karo")

    return str(path)