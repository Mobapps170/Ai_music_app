# app/schemas.py
from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict, Field, model_validator

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool = True
    created_at: datetime | None = None

class AdminCreateIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, description="At least 8 characters")
    full_name: str = Field(min_length=1, max_length=120)

# Category schemas PEHLE, kyunki SongOut inhe use karta hai
class CategoryIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)

class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str

class SongUpdate(BaseModel):
    title: str | None = None
    artist: str | None = None
    is_active: bool | None = None
    category_ids: list[int] | None = None
    youtube_url: str | None = None      # NAYA (khaali string "" bhejoge to link hat jayega)

class SongOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    artist: str
    duration_sec: int | None
    ai_model_used: str | None
    play_count: int
    created_at: datetime
    categories: list[CategoryOut] = []
    youtube_url: str | None = None  # NAYA
    cover_url: str | None = None

class SongList(BaseModel):
    total: int
    items: list[SongOut]

class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, description="At least 8 characters")
    confirm_password: str = Field(description="Must match new_password")

    @model_validator(mode="after")
    def verify_passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirm password do not match")
        return self

class ForgotPasswordIn(BaseModel):
    email: EmailStr

class ResetPasswordIn(BaseModel):
    token: str
    new_password: str = Field(min_length=8, description="At least 8 characters")

class ShareOut(BaseModel):
    song_id: int
    title: str
    youtube_url: str
    share_text: str