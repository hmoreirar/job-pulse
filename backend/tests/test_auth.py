import uuid

from tests.config import TEST_API_KEY, make_settings
from tests.conftest import build_client


class TestAPIKeyAuth:
    def test_list_jobs_is_public(self, anon_client):
        resp = anon_client.get("/api/v1/jobs")
        assert resp.status_code == 200

    def test_list_companies_is_public(self, anon_client):
        resp = anon_client.get("/api/v1/companies")
        assert resp.status_code == 200

    def test_create_company_without_key_returns_401(self, anon_client):
        resp = anon_client.post("/api/v1/companies", json={"name": "NoKey"})
        assert resp.status_code == 401

    def test_create_company_with_wrong_key_returns_401(self, anon_client):
        resp = anon_client.post(
            "/api/v1/companies",
            json={"name": "BadKey"},
            headers={"X-API-Key": "wrong-key"},
        )
        assert resp.status_code == 401

    def test_create_company_with_empty_key_returns_401(self, anon_client):
        resp = anon_client.post(
            "/api/v1/companies",
            json={"name": "EmptyKey"},
            headers={"X-API-Key": ""},
        )
        assert resp.status_code == 401

    def test_update_without_key_returns_401(self, anon_client):
        resp = anon_client.patch(
            f"/api/v1/companies/{uuid.uuid4()}", json={"name": "X"}
        )
        assert resp.status_code == 401

    def test_delete_without_key_returns_401(self, anon_client):
        resp = anon_client.delete(f"/api/v1/companies/{uuid.uuid4()}")
        assert resp.status_code == 401

    def test_job_mutations_without_key_return_401(self, anon_client):
        payload = {
            "company_id": str(uuid.uuid4()),
            "title": "T",
            "source": "getonboard",
        }
        assert anon_client.post("/api/v1/jobs", json=payload).status_code == 401
        assert (
            anon_client.patch(f"/api/v1/jobs/{uuid.uuid4()}", json={}).status_code
            == 401
        )
        assert anon_client.delete(f"/api/v1/jobs/{uuid.uuid4()}").status_code == 401

    def test_mutations_without_configured_keys_return_401(self):
        client = build_client(make_settings(API_KEYS=""))
        resp = client.post("/api/v1/companies", json={"name": "NoKeys"})
        assert resp.status_code == 401

    def test_unauthorized_response_includes_challenge(self, anon_client):
        resp = anon_client.post("/api/v1/companies", json={"name": "X"})
        assert resp.headers.get("WWW-Authenticate") == "ApiKey"

    def test_valid_key_allows_create(self, client, clean_db):
        resp = client.post("/api/v1/companies", json={"name": "Auth Corp"})
        assert resp.status_code == 201

    def test_second_configured_key_is_accepted(self, clean_db):
        client = build_client(make_settings(API_KEYS="key-one,key-two"))
        resp = client.post(
            "/api/v1/companies",
            json={"name": "SecondKey"},
            headers={"X-API-Key": "key-two"},
        )
        assert resp.status_code == 201

    def test_test_api_key_constant_matches_settings(self):
        assert TEST_API_KEY in make_settings().api_keys
