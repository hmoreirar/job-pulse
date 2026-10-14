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
