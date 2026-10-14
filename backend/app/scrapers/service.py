import logging
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.company import Company
from app.models.job import Job, Source
from app.repositories.company import CompanyRepository
from app.repositories.job import JobRepository
from app.schemas.job import JobCreate, JobUpdate
from app.scrapers.schemas import JobData

logger = logging.getLogger(__name__)


def _trim_raw_data(raw_data: dict | None) -> dict | None:
    if raw_data is None:
        return None
    trimmed = dict(raw_data)
    attributes = trimmed.get("attributes")
    if isinstance(attributes, dict):
        trimmed["attributes"] = {
            key: value for key, value in attributes.items() if key != "description"
        }
    return trimmed


class ScraperService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.company_repo = CompanyRepository(Company, db)
        self.job_repo = JobRepository(Job, db)

    async def persist(self, data: list[JobData]) -> set[str]:
        inserted = 0
        updated = 0
        failed = 0
        seen: set[str] = set()

        for item in data:
            try:
                company = await self._resolve_company(item)
                is_new, dedup_key = await self._upsert_job(company, item)
                seen.add(dedup_key)
                if is_new:
                    inserted += 1
                else:
                    updated += 1
            except Exception:
                logger.exception("Failed to process job: %s", item.title)
                failed += 1

        await self.db.commit()

        logger.info("Inserted: %d  Updated: %d  Failed: %d", inserted, updated, failed)
        return seen

    async def mark_missing_inactive(
        self, source: Source, seen_dedup_keys: set[str]
    ) -> int:
        if not seen_dedup_keys:
            logger.warning("Empty batch for %s; skipping deactivation", source)
            return 0
        deactivated = await self.job_repo.deactivate_missing(source, seen_dedup_keys)
        await self.db.commit()
        return deactivated

    async def _resolve_company(self, item: JobData) -> Company | None:
        if not item.company_name:
            return None
        return await self.company_repo.get_or_create_by_name(item.company_name)

    async def _upsert_job(
        self, company: Company | None, item: JobData
    ) -> tuple[bool, str]:
        now = datetime.now(timezone.utc)

        create_data = JobCreate(
            company_id=company.id if company is not None else None,
            title=item.title,
            description=item.description,
            location=item.location,
            salary_min=item.salary_min,
            salary_max=item.salary_max,
            currency=item.currency,
            employment_type=item.employment_type,
            experience_level=item.experience_level,
            source=item.source,
            external_id=item.external_id,
            source_url=item.source_url,
            posted_at=item.posted_at,
            scraped_at=now,
            raw_data=_trim_raw_data(item.raw_data),
            is_active=True,
        )

        existing = await self.job_repo.get_by_dedup_key(
            create_data.source, create_data.dedup_key
        )

        if existing:
            update_data = JobUpdate(
                title=item.title,
                description=item.description,
                location=item.location,
                salary_min=item.salary_min,
                salary_max=item.salary_max,
                currency=item.currency,
                employment_type=item.employment_type,
                experience_level=item.experience_level,
                source_url=item.source_url,
                posted_at=item.posted_at,
                scraped_at=now,
                is_active=True,
            )
            await self.job_repo.update(existing, update_data)
            return False, create_data.dedup_key

        await self.job_repo.create(create_data)
        return True, create_data.dedup_key
