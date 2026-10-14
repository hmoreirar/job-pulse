import asyncio
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.dedup import compute_dedup_key
from app.models import target_metadata
from app.models.company import Company
from app.models.job import Job, Source
from app.repositories.company import CompanyRepository
from app.schemas.job import JobCreate
from app.scrapers.schemas import JobData
from app.scrapers.service import ScraperService
from tests.config import TEST_DATABASE_URL


@pytest.fixture
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(target_metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(target_metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def session(engine):
    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session


class TestDedupKey:
    def test_external_id_takes_precedence(self):
        base = dict(
            source="getonboard",
            external_id="abc",
            source_url="https://x.test/j/1",
            title="T",
            company_id=None,
            posted_at=None,
        )
        other = dict(base, title="Other", source_url="https://x.test/j/2")
        assert compute_dedup_key(**base) == compute_dedup_key(**other)

    def test_source_url_used_without_external_id(self):
        base = dict(
            source="getonboard",
            external_id=None,
            source_url="https://x.test/j/1",
            title="T",
            company_id=None,
            posted_at=None,
        )
        other = dict(base, title="Other")
        assert compute_dedup_key(**base) == compute_dedup_key(**other)

    def test_content_fallback_varies_with_title(self):
        base = dict(
            source="getonboard",
            external_id=None,
            source_url=None,
            title="T",
            company_id=uuid.uuid4(),
            posted_at=None,
        )
        assert compute_dedup_key(**base) == compute_dedup_key(**base)
        assert compute_dedup_key(**base) != compute_dedup_key(**dict(base, title="O"))


class TestJobCreateDedupKey:
    def test_computed_automatically(self):
        data = JobCreate(company_id=uuid.uuid4(), title="T", source=Source.GETONBOARD)
        expected = compute_dedup_key(
            source="getonboard",
            external_id=None,
            source_url=None,
            title="T",
            company_id=data.company_id,
            posted_at=None,
        )
        assert data.dedup_key == expected

    def test_explicit_key_is_respected(self):
        data = JobCreate(
            company_id=uuid.uuid4(),
            title="T",
            source=Source.GETONBOARD,
            dedup_key="fixed",
        )
        assert data.dedup_key == "fixed"


class TestCompanyNameUniqueness:
    async def test_get_or_create_reuses_existing_company(self, session):
        repo = CompanyRepository(Company, session)
        first = await repo.get_or_create_by_name("Acme")
        second = await repo.get_or_create_by_name("Acme")
        assert first.id == second.id

    async def test_get_or_create_is_atomic_under_concurrency(self, engine):
        session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)

        async def create_and_commit():
            async with session_factory() as session:
                repo = CompanyRepository(Company, session)
                company = await repo.get_or_create_by_name("RaceCo")
                await session.commit()
                return company.id

        first_id, second_id = await asyncio.gather(
            create_and_commit(), create_and_commit()
        )
        assert first_id == second_id

        async with session_factory() as session:
            count = await session.scalar(
                select(func.count())
                .select_from(Company)
                .where(Company.name == "RaceCo")
            )
            assert count == 1


class TestScraperDeduplication:
    async def test_persist_is_idempotent(self, session):
        service = ScraperService(session)
        data = [
            JobData(title="Solo", company_name="DedupeCo", source=Source.GETONBOARD)
        ]
        await service.persist(data)
        await service.persist(data)

        count = await session.scalar(select(func.count()).select_from(Job))
        assert count == 1

    async def test_job_without_company_name_has_no_company(self, session):
        service = ScraperService(session)
        await service.persist([JobData(title="Orphan", source=Source.GETONBOARD)])

        job = (await session.execute(select(Job))).scalars().one()
        assert job.company_id is None

    async def test_raw_data_drops_raw_description(self, session):
        service = ScraperService(session)
        raw = {
            "id": "raw-1",
            "attributes": {"title": "T", "description": "<p>huge payload</p>"},
        }
        await service.persist(
            [
                JobData(
                    title="Raw",
                    company_name="RawCo",
                    source=Source.GETONBOARD,
                    raw_data=raw,
                )
            ]
        )

        job = (await session.execute(select(Job))).scalars().one()
        assert "description" not in job.raw_data["attributes"]
        assert job.raw_data["attributes"]["title"] == "T"
        assert raw["attributes"]["description"] == "<p>huge payload</p>"


class TestDeactivation:
    async def test_persist_returns_seen_dedup_keys(self, session):
        service = ScraperService(session)
        seen = await service.persist(
            [
                JobData(
                    title="One",
                    company_name="DeactCo",
                    source=Source.GETONBOARD,
                    external_id="one-1",
                ),
                JobData(
                    title="Two",
                    company_name="DeactCo",
                    source=Source.GETONBOARD,
                    external_id="two-2",
                ),
            ]
        )
        assert len(seen) == 2

    async def test_unseen_jobs_are_deactivated(self, session):
        service = ScraperService(session)
        await service.persist(
            [
                JobData(
                    title="Kept",
                    company_name="DeactCo",
                    source=Source.GETONBOARD,
                    external_id="k-1",
                ),
                JobData(
                    title="Gone",
                    company_name="DeactCo",
                    source=Source.GETONBOARD,
                    external_id="g-1",
                ),
            ]
        )
        kept_key = compute_dedup_key(
            source="getonboard",
            external_id="k-1",
            source_url=None,
            title="Kept",
            company_id=None,
            posted_at=None,
        )

        deactivated = await service.mark_missing_inactive(Source.GETONBOARD, {kept_key})
        assert deactivated == 1

        jobs = {
            job.external_id: job
            for job in (await session.execute(select(Job))).scalars().all()
        }
        assert jobs["k-1"].is_active is True
        assert jobs["g-1"].is_active is False

    async def test_empty_batch_deactivates_nothing(self, session):
        service = ScraperService(session)
        await service.persist(
            [
                JobData(
                    title="Solo",
                    company_name="DeactCo",
                    source=Source.GETONBOARD,
                    external_id="s-1",
                )
            ]
        )

        deactivated = await service.mark_missing_inactive(Source.GETONBOARD, set())
        assert deactivated == 0

        job = (await session.execute(select(Job))).scalars().one()
        assert job.is_active is True

    async def test_other_sources_are_untouched(self, session):
        service = ScraperService(session)
        await service.persist(
            [
                JobData(
                    title="GO",
                    company_name="DeactCo",
                    source=Source.GETONBOARD,
                    external_id="go-1",
                ),
                JobData(
                    title="LI",
                    company_name="DeactCo",
                    source=Source.LINKEDIN,
                    external_id="li-1",
                ),
            ]
        )

        deactivated = await service.mark_missing_inactive(
            Source.GETONBOARD, {"unknown-key"}
        )
        assert deactivated == 1

        jobs = {
            job.source: job
            for job in (await session.execute(select(Job))).scalars().all()
        }
        assert jobs[Source.GETONBOARD].is_active is False
        assert jobs[Source.LINKEDIN].is_active is True

    async def test_reappearing_job_is_reactivated(self, session):
        service = ScraperService(session)
        data = [
            JobData(
                title="Back",
                company_name="DeactCo",
                source=Source.GETONBOARD,
                external_id="b-1",
            )
        ]
        seen = await service.persist(data)
        await service.mark_missing_inactive(Source.GETONBOARD, {"other-key"})
        job = (await session.execute(select(Job))).scalars().one()
        assert job.is_active is False

        await service.persist(data)
        await service.mark_missing_inactive(Source.GETONBOARD, seen)
        job = (await session.execute(select(Job))).scalars().one()
        assert job.is_active is True


class TestConflictAPI:
    def test_duplicate_company_name_returns_409(self, client, clean_db):
        first = client.post("/api/v1/companies", json={"name": "Dup"})
        second = client.post("/api/v1/companies", json={"name": "Dup"})
        assert first.status_code == 201
        assert second.status_code == 409

    def test_duplicate_job_external_id_returns_409(self, client, clean_db):
        company = client.post("/api/v1/companies", json={"name": "DupJobCo"}).json()
        payload = {
            "company_id": company["id"],
            "title": "T",
            "source": "getonboard",
            "external_id": "ext-1",
        }
        assert client.post("/api/v1/jobs", json=payload).status_code == 201
        assert client.post("/api/v1/jobs", json=payload).status_code == 409

    def test_duplicate_job_content_returns_409(self, client, clean_db):
        company = client.post("/api/v1/companies", json={"name": "DupContentCo"}).json()
        payload = {
            "company_id": company["id"],
            "title": "Same Title",
            "source": "getonboard",
        }
        assert client.post("/api/v1/jobs", json=payload).status_code == 201
        assert client.post("/api/v1/jobs", json=payload).status_code == 409
