import uuid


class TestCompanyAPI:
    def test_create_company_returns_201(self, client, clean_db):
        resp = client.post("/api/v1/companies", json={"name": "Tech Corp"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Tech Corp"
        assert "id" in data

    def test_list_companies(self, client, clean_db):
        client.post("/api/v1/companies", json={"name": "Alpha Corp"})
        client.post("/api/v1/companies", json={"name": "Beta Corp"})
        resp = client.get("/api/v1/companies")
        assert resp.status_code == 200
        names = [c["name"] for c in resp.json()]
        assert "Alpha Corp" in names
        assert "Beta Corp" in names

    def test_get_company_by_id(self, client, clean_db):
        created = client.post("/api/v1/companies", json={"name": "Gamma Corp"}).json()
        resp = client.get(f"/api/v1/companies/{created['id']}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Gamma Corp"

    def test_get_company_returns_404(self, client, clean_db):
        resp = client.get(f"/api/v1/companies/{uuid.uuid4()}")
        assert resp.status_code == 404

    def test_update_company(self, client, clean_db):
        created = client.post("/api/v1/companies", json={"name": "Delta Corp"}).json()
        resp = client.patch(
            f"/api/v1/companies/{created['id']}", json={"location": "Remote"}
        )
        assert resp.status_code == 200
        assert resp.json()["location"] == "Remote"

    def test_update_company_returns_404(self, client, clean_db):
        resp = client.patch(f"/api/v1/companies/{uuid.uuid4()}", json={"name": "X"})
        assert resp.status_code == 404

    def test_delete_company(self, client, clean_db):
        created = client.post("/api/v1/companies", json={"name": "Epsilon Corp"}).json()
        resp = client.delete(f"/api/v1/companies/{created['id']}")
        assert resp.status_code == 204

    def test_delete_company_returns_404(self, client, clean_db):
        resp = client.delete(f"/api/v1/companies/{uuid.uuid4()}")
        assert resp.status_code == 404


class TestJobAPI:
    def _create_company(self, client, name="JobCo"):
        return client.post("/api/v1/companies", json={"name": name}).json()

    def _create_job(self, client, company_id, title="API Job", **overrides):
        payload = {
            "company_id": str(company_id),
            "title": title,
            "description": "Test description",
            "location": "Remote",
            "salary_min": 1000,
            "salary_max": 5000,
            "currency": "USD",
            "employment_type": "full_time",
            "experience_level": "mid",
            "source": "getonboard",
            "external_id": str(uuid.uuid4()),
            "is_active": True,
        }
        payload.update(overrides)
        return client.post("/api/v1/jobs", json=payload)

    def test_create_job_returns_201(self, client, clean_db):
        company = self._create_company(client)
        resp = self._create_job(client, company["id"])
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "API Job"
        assert data["source"] == "getonboard"

    def test_get_job_by_id(self, client, clean_db):
        company = self._create_company(client)
        created = self._create_job(client, company["id"]).json()
        resp = client.get(f"/api/v1/jobs/{created['id']}")
        assert resp.status_code == 200
        assert resp.json()["title"] == "API Job"

    def test_get_job_returns_404(self, client, clean_db):
        resp = client.get(f"/api/v1/jobs/{uuid.uuid4()}")
        assert resp.status_code == 404

    def test_update_job(self, client, clean_db):
        company = self._create_company(client)
        created = self._create_job(client, company["id"]).json()
        resp = client.patch(f"/api/v1/jobs/{created['id']}", json={"title": "Renamed"})
        assert resp.status_code == 200
        assert resp.json()["title"] == "Renamed"

    def test_update_job_returns_404(self, client, clean_db):
        resp = client.patch(f"/api/v1/jobs/{uuid.uuid4()}", json={"title": "X"})
        assert resp.status_code == 404

    def test_delete_job(self, client, clean_db):
        company = self._create_company(client)
        created = self._create_job(client, company["id"]).json()
        resp = client.delete(f"/api/v1/jobs/{created['id']}")
        assert resp.status_code == 204

    def test_delete_job_returns_404(self, client, clean_db):
        resp = client.delete(f"/api/v1/jobs/{uuid.uuid4()}")
        assert resp.status_code == 404

    def test_filter_by_salary_min(self, client, clean_db):
        company = self._create_company(client, "SalaryCo")
        self._create_job(
            client, company["id"], title="Low Pay", salary_min=1000, salary_max=2000
        )
        self._create_job(
            client, company["id"], title="High Pay", salary_min=90000, salary_max=120000
        )
        resp = client.get("/api/v1/jobs?salary_min=50000")
        assert resp.status_code == 200
        titles = [j["title"] for j in resp.json()["items"]]
        assert "High Pay" in titles
        assert "Low Pay" not in titles

    def test_filter_by_salary_max(self, client, clean_db):
        company = self._create_company(client, "SalaryCo")
        self._create_job(
            client, company["id"], title="Low Pay", salary_min=1000, salary_max=2000
        )
        self._create_job(
            client, company["id"], title="High Pay", salary_min=90000, salary_max=120000
        )
        resp = client.get("/api/v1/jobs?salary_max=10000")
        assert resp.status_code == 200
        titles = [j["title"] for j in resp.json()["items"]]
        assert "Low Pay" in titles
        assert "High Pay" not in titles

    def test_filter_by_posted_after(self, client, clean_db):
        company = self._create_company(client, "PostedCo")
        self._create_job(
            client,
            company["id"],
            title="Old Job",
            posted_at="2024-01-01T00:00:00Z",
        )
        self._create_job(
            client,
            company["id"],
            title="New Job",
            posted_at="2025-01-01T00:00:00Z",
        )
        resp = client.get("/api/v1/jobs?posted_after=2024-06-01T00:00:00Z")
        assert resp.status_code == 200
        titles = [j["title"] for j in resp.json()["items"]]
        assert "New Job" in titles
        assert "Old Job" not in titles

    def test_create_job_with_source_url(self, client, clean_db):
        company = self._create_company(client, "UrlCo")
        resp = self._create_job(
            client, company["id"], source_url="https://x.test/jobs/1"
        )
        assert resp.status_code == 201
        assert resp.json()["source_url"] == "https://x.test/jobs/1"

    def test_update_job_salary(self, client, clean_db):
        company = self._create_company(client, "SalaryUpCo")
        created = self._create_job(client, company["id"]).json()
        resp = client.patch(
            f"/api/v1/jobs/{created['id']}",
            json={"salary_min": 2000, "salary_max": 8000},
        )
        assert resp.status_code == 200
        assert resp.json()["salary_min"] == "2000.00"
        assert resp.json()["salary_max"] == "8000.00"

    def test_update_job_source_url(self, client, clean_db):
        company = self._create_company(client, "UrlUpCo")
        created = self._create_job(client, company["id"]).json()
        resp = client.patch(
            f"/api/v1/jobs/{created['id']}",
            json={"source_url": "https://x.test/jobs/2"},
        )
        assert resp.status_code == 200
        assert resp.json()["source_url"] == "https://x.test/jobs/2"

    def test_page_out_of_range_returns_400(self, client, clean_db):
        company = self._create_company(client, "RangeCo")
        self._create_job(client, company["id"])
        resp = client.get("/api/v1/jobs?page=999")
        assert resp.status_code == 400

    def test_empty_result_set_returns_200(self, client, clean_db):
        resp = client.get("/api/v1/jobs?page=1")
        assert resp.status_code == 200
        assert resp.json()["items"] == []
