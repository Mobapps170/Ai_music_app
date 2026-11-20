# app/main.py
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
from app.routers import auth, admin, songs

Base.metadata.create_all(bind=engine)   # shuru me kaafi hai, baad me Alembic lagana

app = FastAPI(title="AI Music Streaming API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(songs.router)

# Mount the admin panel at /panel (not /admin — that prefix is taken by the API)
# Path is relative to this file so it works from any working directory.
_admin_static = Path(__file__).parent / "static" / "admin"
app.mount("/panel", StaticFiles(directory=str(_admin_static), html=True), name="admin-panel")