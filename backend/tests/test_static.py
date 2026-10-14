from tests.config import make_settings
from tests.conftest import build_client


def _static_dir(tmp_path):
    (tmp_path / "index.html").write_text("<html><body>app</body></html>")
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "app.js").write_text("console.log(1)")
    return tmp_path


class TestStaticFrontend:
    def test_serves_index_at_root(self, tmp_path):
        client = build_client(make_settings(STATIC_DIR=str(_static_dir(tmp_path))))
        resp = client.get("/")
        assert resp.status_code == 200
        assert "app" in resp.text

    def test_spa_fallback_for_unknown_routes(self, tmp_path):
        client = build_client(make_settings(STATIC_DIR=str(_static_dir(tmp_path))))
        resp = client.get("/ofertas/cualquier-cosa")
        assert resp.status_code == 200
        assert "app" in resp.text

    def test_serves_asset_files(self, tmp_path):
        client = build_client(make_settings(STATIC_DIR=str(_static_dir(tmp_path))))
        resp = client.get("/assets/app.js")
        assert resp.status_code == 200
        assert "console.log" in resp.text

    def test_api_still_works(self, tmp_path):
        client = build_client(make_settings(STATIC_DIR=str(_static_dir(tmp_path))))
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_does_not_serve_files_outside_static_dir(self, tmp_path):
        static_dir = _static_dir(tmp_path)
        secret = tmp_path.parent / "secret.txt"
        secret.write_text("secret")
        client = build_client(make_settings(STATIC_DIR=str(static_dir)))
        resp = client.get("/../secret.txt")
        assert resp.status_code == 200
        assert "secret" not in resp.text

    def test_no_static_dir_serves_nothing(self):
        client = build_client(make_settings(STATIC_DIR=""))
        assert client.get("/").status_code == 404
