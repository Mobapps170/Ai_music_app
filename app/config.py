# app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./music.db"
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_MINUTES: int = 60

    # Email / SMTP (Gmail App Password)
    EMAIL_HOST: str = "smtp.gmail.com"
    EMAIL_PORT: int = 587
    EMAIL_HOST_USER: str = "yrstogi@gmail.com"
    EMAIL_HOST_PASSWORD: str = "wetjnnbsluvuuaof"
    EMAIL_FROM_NAME: str = "AI Music Admin"

    # How long a password-reset token is valid (minutes)
    RESET_TOKEN_MINUTES: int = 30

    # Public base URL for media URLs (e.g. http://66.116.198.68:8088, no trailing slash)
    PUBLIC_BASE_URL: str = ""

settings = Settings()