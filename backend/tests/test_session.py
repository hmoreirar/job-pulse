import asyncio

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

import app.db.session as session_module
from app.core.config import Settings
from tests.config import make_settings


@pytest.fixture
def fresh_engine():
    asyncio.run(session_module.dispose_engine())
    yield
    asyncio.run(session_module.dispose_engine())


def test_invalid_database_url_raises_clear_error(fresh_engine, monkeypatch):
    monkeypatch.setattr(
        session_module,
        "get_settings",
        lambda: Settings(ENVIRONMENT="test", DATABASE_URL="foo://bar"),
    )
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        session_module.get_engine()


def test_missing_database_url_raises_clear_error(fresh_engine, monkeypatch):
    monkeypatch.setattr(
        session_module,
        "get_settings",
        lambda: Settings(ENVIRONMENT="test", DATABASE_URL=""),
    )
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        session_module.get_engine()


def test_get_engine_is_idempotent(fresh_engine, monkeypatch):
    monkeypatch.setattr(session_module, "get_settings", make_settings)
    first = session_module.get_engine()
    second = session_module.get_engine()
    assert isinstance(first, AsyncEngine)
    assert first is second


def test_get_session_factory_is_stable(fresh_engine, monkeypatch):
    monkeypatch.setattr(session_module, "get_settings", make_settings)
    assert session_module.get_session_factory() is session_module.get_session_factory()
