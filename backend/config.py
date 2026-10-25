from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAX_CODE_BYTES = 100_000
MAX_CODE_CHARACTERS = 60_000


class Settings(BaseSettings):
    """Environment configuration. Secrets never travel to the browser."""

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", extra="ignore")
    database_url: str = (
        f"sqlite:///{(PROJECT_ROOT / 'backend' / 'reviews.db').as_posix()}"
    )
    ai_provider: Literal["ollama", "openai-compatible", "disabled"] = "ollama"
    ai_base_url: str = "http://127.0.0.1:11434"
    ai_model: str = "qwen3:8b"
    ai_api_key: str = ""
    ai_timeout: float = Field(default=90, ge=1, le=300)
    github_token: str = ""
    cors_origins: list[str] = ["http://localhost:5174", "http://127.0.0.1:5174"]
    analyzer_timeout: int = Field(default=25, ge=1, le=120)


@lru_cache
def get_settings() -> Settings:
    return Settings()
