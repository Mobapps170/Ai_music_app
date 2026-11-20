from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Song, User, Category
from app.schemas import SongOut, SongUpdate, CategoryIn, CategoryOut
from app.security import admin_only
from app.storage import save_audio
import re

router = APIRouter(prefix="/admin", tags=["Admin"])
@router.post("/songs", response_model=SongOut, status_code=201)
def add_song(
    title: str = Form(...),
    artist: str = Form("AI Generated"),
    category_ids: str | None = Form(None, description="Comma separated, e.g. 1,3"),
    ai_model_used: str | None = Form(None),
    file: UploadFile = File(...),
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    categories = []
    if category_ids:
        try:
            ids = [int(i) for i in category_ids.split(",") if i.strip()]
        except ValueError:
            raise HTTPException(400, "category_ids sirf numbers hone chahiye, jaise 1,3")
        categories = db.query(Category).filter(Category.id.in_(ids)).all()
        if len(categories) != len(set(ids)):
            raise HTTPException(400, "Koi category ID galat hai")

    try:
        path, duration = save_audio(file)
    except ValueError as e:
        raise HTTPException(400, str(e))

    song = Song(title=title, artist=artist, ai_model_used=ai_model_used,
                file_path=path, duration_sec=duration, uploaded_by=admin.id,
                categories=categories)
    db.add(song); db.commit(); db.refresh(song)
    return song

@router.put("/songs/{song_id}", response_model=SongOut)
def update_song(song_id: int, data: SongUpdate,
                _: User = Depends(admin_only), db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(404, "Song not found")
    fields = data.model_dump(exclude_unset=True)
    category_ids = fields.pop("category_ids", None)
    for k, v in fields.items():
        setattr(song, k, v)
    if category_ids is not None:
        cats = db.query(Category).filter(Category.id.in_(category_ids)).all()
        if len(cats) != len(set(category_ids)):
            raise HTTPException(400, "Koi category ID galat hai")
        song.categories = cats
    db.commit(); db.refresh(song)
    return song
@router.delete("/songs/{song_id}", status_code=204)
def delete_song(song_id: int, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(404, "Song not found")
    Path(song.file_path).unlink(missing_ok=True)
    db.delete(song); db.commit()

def make_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryIn, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    slug = make_slug(data.name)
    if db.query(Category).filter((Category.slug == slug) | (Category.name == data.name)).first():
        raise HTTPException(400, "Category already exists")
    cat = Category(name=data.name.strip(), slug=slug)
    db.add(cat); db.commit(); db.refresh(cat)
    return cat

@router.put("/categories/{cat_id}", response_model=CategoryOut)
def update_category(cat_id: int, data: CategoryIn, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    cat = db.get(Category, cat_id)
    if not cat:
        raise HTTPException(404, "Category not found")
    cat.name = data.name.strip()
    cat.slug = make_slug(data.name)
    db.commit(); db.refresh(cat)
    return cat

@router.delete("/categories/{cat_id}", status_code=204)
def delete_category(cat_id: int, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    cat = db.get(Category, cat_id)
    if not cat:
        raise HTTPException(404, "Category not found")
    db.delete(cat); db.commit()    