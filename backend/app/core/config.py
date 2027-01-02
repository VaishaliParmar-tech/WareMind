from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str = Field(min_length=32)  # no default: the app must not start with a weak key
    token_minutes: int = 480
    cors_origins: str = "http://localhost:5173"
    allow_registration: bool = True  # set to false to stop new companies signing up
    brevo_api_key: str = ""  # both empty: low-stock emails are off
    alert_from_email: str = ""  # a sender verified in Brevo
    render_external_url: str = ""  # set by Render; used for the button in emails
    static_dir: str = str(Path(__file__).resolve().parents[3] / "frontend" / "dist")

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        """Hosting services hand out postgresql:// (or postgres://) addresses; this app uses the psycopg driver."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
