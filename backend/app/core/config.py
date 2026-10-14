from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    APP_NAME: str = "JobPulse"
    VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str
    API_KEYS: str = ""
    CORS_ORIGINS: str = ""
    STATIC_DIR: str = ""

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        if not isinstance(value, str) or not value:
            return value
        url = value
        for scheme in ("postgres://", "postgresql://"):
            if url.startswith(scheme):
                url = url.replace(scheme, "postgresql+psycopg://", 1)
                break
        is_local = "localhost" in url or "127.0.0.1" in url
        if (
            url.startswith("postgresql+psycopg://")
            and "sslmode=" not in url
            and not is_local
        ):
            url += "?sslmode=require"
        return url

    @property
    def api_keys(self) -> frozenset[str]:
        return frozenset(key.strip() for key in self.API_KEYS.split(",") if key.strip())

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()
        ]

    @property
    def static_dir(self) -> Path | None:
        return Path(self.STATIC_DIR) if self.STATIC_DIR else None


@lru_cache
def get_settings() -> Settings:  # pragma: no cover - trivial wrapper around Settings
    return Settings()
