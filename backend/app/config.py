"""
Application configuration — loads from environment variables.
"""

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache

# Resolve .env path relative to this file (always backend/.env)
_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """All application settings, loaded from .env file."""

    # App
    app_env: str = Field(default="development")
    app_debug: bool = Field(default=True)
    app_port: int = Field(default=8000)

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./meeting_notes.db"
    )
    database_url_sync: str = Field(
        default="sqlite:///./meeting_notes.db"
    )

    # AI / LLM
    openai_api_key: str = Field(default="")
    anthropic_api_key: str = Field(default="")
    llm_model: str = Field(default="gpt-4o")

    # Whisper (options: tiny, base, small, medium, large-v2, large-v3)
    # 'medium' is best balance of speed and accuracy, 'large-v3' for max quality
    whisper_model_size: str = Field(default="medium")

    # Email
    smtp_host: str = Field(default="smtp.gmail.com")
    smtp_port: int = Field(default=587)
    smtp_user: str = Field(default="")
    smtp_pass: str = Field(default="")
    email_from: str = Field(default="")
    email_from_name: str = Field(default="Meeting Notes Agent")

    # Zoom
    zoom_client_id: str = Field(default="")
    zoom_client_secret: str = Field(default="")
    zoom_account_id: str = Field(default="")

    # Google Meet
    google_credentials_json: str = Field(default="")

    # Microsoft Teams
    teams_app_id: str = Field(default="")
    teams_app_secret: str = Field(default="")
    teams_tenant_id: str = Field(default="")

    # OpenClaw (future)
    openclaw_api_key: str = Field(default="")
    openclaw_endpoint: str = Field(default="https://api.openclaw.ai")

    model_config = {
        "env_file": str(_ENV_FILE),
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
