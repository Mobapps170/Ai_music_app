# app/models.py
import enum
from datetime import datetime
from pathlib import Path
from sqlalchemy import String, ForeignKey, DateTime, Enum, Table, Column, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.config import settings
from app.database import Base

class Role(str, enum.Enum):
    admin = "admin"
    user = "user"

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.user)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

song_categories = Table(
    "song_categories",
    Base.metadata,
    Column("song_id", ForeignKey("songs.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True),
)

class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)  # "lofi", "sad"

class Song(Base):
    __tablename__ = "songs"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    artist: Mapped[str] = mapped_column(String(200), default="AI Generated")
    duration_sec: Mapped[int | None]
    file_path: Mapped[str] = mapped_column(String(500))
    ai_model_used: Mapped[str | None] = mapped_column(String(100))
    youtube_url: Mapped[str | None] = mapped_column(String(500))
    cover_path: Mapped[str | None] = mapped_column(String(500))
    play_count: Mapped[int] = mapped_column(default=0)
    is_active: Mapped[bool] = mapped_column(default=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    categories: Mapped[list["Category"]] = relationship(
        secondary=song_categories, lazy="selectin"
    )

    @property
    def cover_url(self) -> str | None:
        if not self.cover_path:
            return None
        base = settings.PUBLIC_BASE_URL.rstrip("/")
        return f"{base}/media/covers/{Path(self.cover_path).name}"
class Like(Base):
    __tablename__ = "likes"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), primary_key=True)

class PasswordResetToken(Base):
    """Single-use, time-limited tokens for the forgot-password flow."""
    __tablename__ = "password_reset_tokens"
    id:         Mapped[int]      = mapped_column(primary_key=True)
    token:      Mapped[str]      = mapped_column(String(128), unique=True, index=True)
    user_id:    Mapped[int]      = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used:       Mapped[bool]     = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())