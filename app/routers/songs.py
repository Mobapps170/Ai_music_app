# app/routers/songs.py
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Song, Like, User, Category
from app.schemas import SongOut, SongList, CategoryOut,ShareOut
from app.security import get_current_user
from pathlib import Path


router = APIRouter(prefix="/songs", tags=["Songs"])

@router.get("", response_model=SongList)
def list_songs(
    q: str | None = None,
    category: str | None = Query(None, description="Category slug, e.g. lofi"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Song).filter(Song.is_active == True)
    if q:
        query = query.filter(Song.title.ilike(f"%{q}%") | Song.artist.ilike(f"%{q}%"))
    if category:
        query = query.filter(Song.categories.any(Category.slug == category))
    total = query.count()
    items = query.order_by(Song.created_at.desc()).offset((page - 1) * limit).limit(limit).all()
    return {"total": total, "items": items}

@router.get("/categories", response_model=list[CategoryOut])
def list_categories(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.name).all()

@router.get("/{song_id}", response_model=SongOut)
def song_detail(song_id: int, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song or not song.is_active:
        raise HTTPException(404, "Song not found")
    return song

MEDIA_TYPES = {".mp3": "audio/mpeg", ".mp4": "video/mp4", ".m4a": "audio/mp4"}

@router.get("/{song_id}/stream")
def stream(song_id: int, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song or not song.is_active:
        raise HTTPException(404, "Song not found")
    song.play_count += 1
    db.commit()
    media_type = MEDIA_TYPES.get(Path(song.file_path).suffix.lower(), "application/octet-stream")
    return FileResponse(song.file_path, media_type=media_type,
                        content_disposition_type="inline")

@router.get("/{song_id}/share", response_model=ShareOut)
def share_song(song_id: int, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song or not song.is_active:
        raise HTTPException(404, "Song not found")
    if not song.youtube_url:
        raise HTTPException(404, "Is song ka YouTube link abhi set nahi hai")
    return ShareOut(
        song_id=song.id,
        title=song.title,
        youtube_url=song.youtube_url,
        share_text=f"🎵 {song.title}\nYouTube par suno: {song.youtube_url}",
    )
@router.post("/{song_id}/like", status_code=204)
def like(song_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(Song, song_id):
        raise HTTPException(404, "Song not found")
    if not db.get(Like, (user.id, song_id)):
        db.add(Like(user_id=user.id, song_id=song_id)); db.commit()

@router.delete("/{song_id}/like", status_code=204)
def unlike(song_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    like = db.get(Like, (user.id, song_id))
    if like:
        db.delete(like); db.commit()