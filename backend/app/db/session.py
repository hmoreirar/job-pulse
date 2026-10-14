import threading

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None
_init_lock = threading.Lock()


def _build_engine() -> AsyncEngine:
    settings = get_settings()
    if not settings.DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")
    try:
        return create_async_engine(settings.DATABASE_URL, echo=False)
    except Exception as exc:
        raise RuntimeError(
            f"Could not create engine for DATABASE_URL: {settings.DATABASE_URL!r}"
        ) from exc


def get_engine() -> AsyncEngine:
    global _engine, _session_factory
    if _engine is None:
        with _init_lock:
            if _engine is None:
                engine = _build_engine()
                _session_factory = async_sessionmaker(
                    bind=engine,
                    class_=AsyncSession,
                    expire_on_commit=False,
                )
                _engine = engine
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    get_engine()
    assert _session_factory is not None
    return _session_factory


async def dispose_engine() -> None:
    global _engine, _session_factory
    with _init_lock:
        if _engine is not None:
            await _engine.dispose()
        _engine = None
        _session_factory = None


async def get_db():
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
