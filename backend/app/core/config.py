from functools import lru_cache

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

    @property
    def api_keys(self) -> frozenset[str]:
        return frozenset(key.strip() for key in self.API_KEYS.split(",") if key.strip())

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:  # pragma: no cover - trivial wrapper around Settings
    return Settings()
