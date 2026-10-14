from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from tests.config import TEST_DATABASE_URL

BACKEND_ROOT = Path(__file__).resolve().parents[1]
CHECK_DB = "jobpulse_mig_check"


@pytest.fixture
def migration_db(monkeypatch):
    admin_url = make_url(TEST_DATABASE_URL).set(database="postgres")
    target_url = make_url(TEST_DATABASE_URL).set(database=CHECK_DB)

    def run_admin(sql: str) -> None:
        engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
        with engine.connect() as conn:
            conn.execute(text(sql))
        engine.dispose()

    run_admin(f"DROP DATABASE IF EXISTS {CHECK_DB}")
    run_admin(f"CREATE DATABASE {CHECK_DB}")
    monkeypatch.setenv("DATABASE_URL", target_url.render_as_string(hide_password=False))
    yield
    run_admin(f"DROP DATABASE IF EXISTS {CHECK_DB}")


def _alembic_config() -> Config:
    return Config(str(BACKEND_ROOT / "alembic.ini"))


def test_upgrade_matches_models_and_downgrade_reverts(migration_db):
    cfg = _alembic_config()
    command.upgrade(cfg, "head")
    command.check(cfg)
    command.downgrade(cfg, "base")
