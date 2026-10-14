from tests.config import make_settings
from tests.conftest import build_client

ORIGIN = "http://localhost:5173"


class TestCORS:
    def test_preflight_allows_configured_origin(self):
        client = build_client(make_settings(CORS_ORIGINS=ORIGIN))
        resp = client.options(
            "/api/v1/jobs",
            headers={
                "Origin": ORIGIN,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "X-API-Key",
            },
        )
        assert resp.status_code == 200
        assert resp.headers["access-control-allow-origin"] == ORIGIN
        assert "X-API-Key" in resp.headers.get("access-control-allow-headers", "")

    def test_configured_origin_is_echoed(self):
        client = build_client(make_settings(CORS_ORIGINS=ORIGIN))
        resp = client.get("/api/v1/health", headers={"Origin": ORIGIN})
        assert resp.headers.get("access-control-allow-origin") == ORIGIN

    def test_multiple_origins_are_supported(self):
        other = "https://app.jobpulse.example"
        client = build_client(make_settings(CORS_ORIGINS=f"{ORIGIN},{other}"))
        resp = client.get("/api/v1/health", headers={"Origin": other})
        assert resp.headers.get("access-control-allow-origin") == other

    def test_unlisted_origin_is_not_allowed(self):
        client = build_client(make_settings(CORS_ORIGINS=ORIGIN))
        resp = client.get("/api/v1/health", headers={"Origin": "https://evil.example"})
        assert "access-control-allow-origin" not in resp.headers

    def test_no_cors_configured_sends_no_headers(self):
        client = build_client(make_settings(CORS_ORIGINS=""))
        resp = client.get("/api/v1/health", headers={"Origin": ORIGIN})
        assert "access-control-allow-origin" not in resp.headers
