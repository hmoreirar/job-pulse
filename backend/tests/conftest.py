import asyncio
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.config import TEST_API_KEY, TEST_DATABASE_URL, make_settings

os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from app.core.config import Settings, get_settings
from app.main import create_app
from app.models import target_metadata


def build_client(
    settings: Settings, headers: dict[str, str] | None = None
) -> TestClient:
    app = create_app(settings=settings)
    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app, headers=headers or {})


@pytest.fixture(scope="session", autouse=True)
def _pg_trgm():
    async def setup() -> None:
        engine = create_async_engine(TEST_DATABASE_URL)
        async with engine.begin() as conn:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        await engine.dispose()

    asyncio.run(setup())


@pytest.fixture
def client():
    return build_client(make_settings(), headers={"X-API-Key": TEST_API_KEY})


@pytest.fixture
def anon_client():
    return build_client(make_settings())


@pytest.fixture
def clean_db():
    def _clean() -> None:
        async def run() -> None:
            engine = create_async_engine(TEST_DATABASE_URL)
            async with engine.begin() as conn:
                await conn.run_sync(target_metadata.create_all)
                await conn.execute(text("TRUNCATE TABLE jobs, companies"))
            await engine.dispose()

        asyncio.run(run())

    _clean()
    yield
    _clean()
