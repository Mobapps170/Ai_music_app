# app/main.py
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from app.database import Base, engine
from app.routers import auth, admin, songs
from app.storage import COVER_DIR

Base.metadata.create_all(bind=engine)   # shuru me kaafi hai, baad me Alembic lagana


def _ensure_song_cover_column():
    with engine.begin() as conn:
        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(songs)")).fetchall()}
        if "cover_path" not in cols:
            conn.execute(text("ALTER TABLE songs ADD COLUMN cover_path VARCHAR(500)"))


_ensure_song_cover_column()

app = FastAPI(title="AI Music Streaming API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def add_no_cache_headers(request, call_next):
    response = await call_next(request)
    if request.url.path in ("/", "/index.html", "/style.css", "/app.js"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(songs.router)

LEGAL_DIR = Path(__file__).parent / "static" / "legal"

@app.get("/terms", include_in_schema=False)
def terms_page():
    return FileResponse(LEGAL_DIR / "terms.html")

@app.get("/privacy", include_in_schema=False)
def privacy_page():
    return FileResponse(LEGAL_DIR / "privacy.html")

@app.get("/support", include_in_schema=False)
def support_page():
    return FileResponse(LEGAL_DIR / "support.html")
COVER_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media/covers", StaticFiles(directory=str(COVER_DIR)), name="covers")

# Mount the admin panel at / (must be after API routers so API routes take priority)
# Path is relative to this file so it works from any working directory.
_admin_static = Path(__file__).parent / "static" / "admin"
app.mount("/", StaticFiles(directory=str(_admin_static), html=True), name="admin-panel")
