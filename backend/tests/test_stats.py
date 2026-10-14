from datetime import datetime, timedelta, timezone
from decimal import Decimal


class TestStatsAPI:
    def _create_company(self, client, name):
        return client.post("/api/v1/companies", json={"name": name}).json()

    def _create_job(self, client, company_id, **overrides):
        payload = {
            "company_id": str(company_id),
            "title": "Stats Job",
            "source": "getonboard",
            "is_active": True,
        }
        payload.update(overrides)
        return client.post("/api/v1/jobs", json=payload)

    def test_stats_are_public(self, anon_client, clean_db):
        resp = anon_client.get("/api/v1/stats")
        assert resp.status_code == 200

    def test_stats_with_empty_database(self, client, clean_db):
        data = client.get("/api/v1/stats").json()
        assert data["total_jobs"] == 0
        assert data["active_jobs"] == 0
        assert data["jobs_by_source"] == {}
        assert data["salary"] == {"min": None, "avg": None, "max": None, "count": 0}
        assert data["top_companies"] == []
        assert data["posted_last_30_days"] == 0

    def test_stats_aggregate_jobs(self, client, clean_db):
        company = self._create_company(client, "StatsCo")
        recent = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        old = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()

        self._create_job(
            client,
            company["id"],
            title="Senior Python",
            employment_type="full_time",
            experience_level="senior",
            salary_min=1000,
            salary_max=3000,
            posted_at=recent,
        )
        self._create_job(
            client,
            company["id"],
            title="Mid Python",
            employment_type="full_time",
            experience_level="mid",
            salary_min=2000,
            salary_max=6000,
            posted_at=old,
            source="linkedin",
        )
        self._create_job(
            client,
            company["id"],
            title="Inactive Python",
            experience_level="mid",
            is_active=False,
            posted_at=old,
        )

        data = client.get("/api/v1/stats").json()

        assert data["total_jobs"] == 3
        assert data["active_jobs"] == 2
        assert data["jobs_by_source"] == {"getonboard": 2, "linkedin": 1}
        assert data["jobs_by_experience_level"] == {"senior": 1, "mid": 2}
        assert data["jobs_by_employment_type"] == {"full_time": 2}
        assert data["posted_last_30_days"] == 1

        salary = data["salary"]
        assert salary["count"] == 2
        assert Decimal(salary["min"]) == Decimal("1000.00")
        assert Decimal(salary["max"]) == Decimal("6000.00")
        assert Decimal(salary["avg"]) == Decimal("3000.00")

        assert data["top_companies"] == [{"name": "StatsCo", "job_count": 3}]
