from tests.config import make_settings


def test_debug_defaults_to_false():
    assert make_settings().DEBUG is False


def test_api_keys_empty_by_default():
    assert make_settings(API_KEYS="").api_keys == frozenset()


def test_api_keys_are_parsed_and_trimmed():
    settings = make_settings(API_KEYS=" alpha , beta ,")
    assert settings.api_keys == frozenset({"alpha", "beta"})


def test_cors_origins_empty_by_default():
    assert make_settings(CORS_ORIGINS="").cors_origins == []


def test_cors_origins_are_parsed_and_trimmed():
    settings = make_settings(
        CORS_ORIGINS=" http://localhost:5173 , https://app.example "
    )
    assert settings.cors_origins == ["http://localhost:5173", "https://app.example"]


def test_database_url_normalizes_postgres_scheme():
    settings = make_settings(DATABASE_URL="postgres://user:pass@host.example/db")
    assert settings.DATABASE_URL.startswith("postgresql+psycopg://")


def test_database_url_adds_ssl_for_remote_hosts():
    settings = make_settings(DATABASE_URL="postgresql://user:pass@host.example/db")
    assert settings.DATABASE_URL.endswith("?sslmode=require")


def test_database_url_keeps_local_urls_untouched():
    original = "postgresql+psycopg://test:test@localhost:5432/test"
    assert make_settings(DATABASE_URL=original).DATABASE_URL == original


def test_database_url_respects_explicit_sslmode():
    settings = make_settings(
        DATABASE_URL="postgres://user:pass@host.example/db?sslmode=prefer"
    )
    assert settings.DATABASE_URL.endswith("?sslmode=prefer")
