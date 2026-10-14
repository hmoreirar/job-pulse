import os

from app.core.config import Settings

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://test:test@localhost:5432/test",
)

TEST_API_KEY = "test-key"


def make_settings(**overrides) -> Settings:
    values: dict = {
        "ENVIRONMENT": "test",
        "DATABASE_URL": TEST_DATABASE_URL,
        "API_KEYS": TEST_API_KEY,
    }
    values.update(overrides)
    return Settings(**values)
