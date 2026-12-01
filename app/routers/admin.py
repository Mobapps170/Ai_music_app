from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Song, User, Category, Role, Like, PasswordResetToken
from app.schemas import SongOut, SongUpdate, CategoryIn, CategoryOut, AdminCreateIn, UserOut
from app.security import admin_only, hash_password
from app.storage import save_audio, save_cover
import re
from app.youtube import clean_youtube_url

router = APIRouter(prefix="/admin", tags=["Admin"])
@router.post("/songs", response_model=SongOut, status_code=201)
def add_song(
    title: str = Form(...),
    artist: str = Form("AI Generated"),
    category_ids: str | None = Form(None, description="Comma separated, e.g. 1,3"),
    ai_model_used: str | None = Form(None),
    file: UploadFile = File(...),
    cover: UploadFile | None = File(None),
    admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
    youtube_url: str | None = Form(None),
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

    yt = None
    if youtube_url and youtube_url.strip():
        try:
            yt = clean_youtube_url(youtube_url)
        except ValueError as e:
            raise HTTPException(400, str(e))

    try:
        path, duration = save_audio(file)
    except ValueError as e:
        raise HTTPException(400, str(e))

    cover_path = None
    if cover and cover.filename:
        try:
            cover_path = save_cover(cover)
        except ValueError as e:
            Path(path).unlink(missing_ok=True)
            raise HTTPException(400, str(e))

    song = Song(title=title, artist=artist, ai_model_used=ai_model_used,
                file_path=path, duration_sec=duration, uploaded_by=admin.id,
                categories=categories, youtube_url=yt, cover_path=cover_path)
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
    if "youtube_url" in fields:
        yt_val = fields["youtube_url"]
        if yt_val and yt_val.strip():
            try:
                fields["youtube_url"] = clean_youtube_url(yt_val)
            except ValueError as e:
                raise HTTPException(400, str(e))
        else:
            fields["youtube_url"] = None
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
    if song.cover_path:
        Path(song.cover_path).unlink(missing_ok=True)
    db.delete(song); db.commit()


@router.put("/songs/{song_id}/cover", response_model=SongOut)
def replace_song_cover(
    song_id: int,
    cover: UploadFile = File(...),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Upload or replace a song's cover image."""
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(404, "Song not found")

    try:
        new_cover_path = save_cover(cover)
    except ValueError as e:
        raise HTTPException(400, str(e))

    old_cover_path = song.cover_path
    song.cover_path = new_cover_path
    db.commit()
    db.refresh(song)

    if old_cover_path and old_cover_path != new_cover_path:
        Path(old_cover_path).unlink(missing_ok=True)
    return song


@router.delete("/songs/{song_id}/cover", status_code=204)
def delete_song_cover(
    song_id: int,
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Remove a song's cover image."""
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(404, "Song not found")

    if song.cover_path:
        Path(song.cover_path).unlink(missing_ok=True)
        song.cover_path = None
        db.commit()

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


# --- Admin User Management ---

@router.get("/admins", response_model=list[UserOut])
def list_admins(_: User = Depends(admin_only), db: Session = Depends(get_db)):
    """List all administrators."""
    return db.query(User).filter(User.role == Role.admin).order_by(User.created_at.desc()).all()


@router.post("/admins", response_model=UserOut, status_code=201)
def add_admin(
    data: AdminCreateIn,
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Create a new administrator account."""
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(400, "Email already registered")

    new_admin = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name.strip(),
        role=Role.admin,
        is_active=True,
    )
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)
    return new_admin


@router.delete("/admins/{admin_id}", status_code=204)
def delete_admin(
    admin_id: int,
    current_admin: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    """Delete an administrator account. Admins cannot delete their own account."""
    if admin_id == current_admin.id:
        raise HTTPException(400, "You cannot delete your own admin account")

    target = db.get(User, admin_id)
    if not target or target.role != Role.admin:
        raise HTTPException(404, "Admin not found")

    # Reassign any songs uploaded by this admin to current_admin to maintain referential integrity
    db.query(Song).filter(Song.uploaded_by == admin_id).update({"uploaded_by": current_admin.id})
    db.query(Like).filter(Like.user_id == admin_id).delete()
    db.query(PasswordResetToken).filter(PasswordResetToken.user_id == admin_id).delete()

    db.delete(target)
    db.commit()

