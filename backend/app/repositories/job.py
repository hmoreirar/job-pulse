import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import selectinload

from app.models.company import Company
from app.models.job import Job, Source
from app.repositories.base import RepositoryBase
from app.schemas.job import JobCreate, JobSearchFilters, JobUpdate


SORT_COLUMN_MAP = {
    "posted_at": Job.posted_at,
    "scraped_at": Job.scraped_at,
    "created_at": Job.created_at,
    "salary_min": Job.salary_min,
    "salary_max": Job.salary_max,
    "title": Job.title,
}


class JobRepository(RepositoryBase[Job, JobCreate, JobUpdate]):
    async def get(self, id: uuid.UUID) -> Job | None:
        stmt = select(Job).options(selectinload(Job.company)).where(Job.id == id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_company(self, company_id: uuid.UUID) -> list[Job]:
        stmt = select(Job).where(Job.company_id == company_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_source(
        self, source: Source, skip: int = 0, limit: int = 100
    ) -> list[Job]:
        stmt = select(Job).where(Job.source == source).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_active(self, skip: int = 0, limit: int = 100) -> list[Job]:
        stmt = select(Job).where(Job.is_active).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_source_external_id(
        self, source: Source, external_id: str
    ) -> Job | None:
        stmt = select(Job).where(
            and_(Job.source == source, Job.external_id == external_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_dedup_key(self, source: Source, dedup_key: str) -> Job | None:
        stmt = select(Job).where(and_(Job.source == source, Job.dedup_key == dedup_key))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_recently_scraped(
        self, since: datetime, limit: int = 100
    ) -> list[Job]:
        stmt = select(Job).where(Job.scraped_at >= since).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def deactivate_missing(
        self, source: Source, seen_dedup_keys: set[str]
    ) -> int:
        if not seen_dedup_keys:
            return 0
        stmt = (
            update(Job)
            .where(
                Job.source == source,
                Job.is_active.is_(True),
                Job.dedup_key.not_in(seen_dedup_keys),
            )
            .values(is_active=False)
        )
        result = await self.db.execute(stmt)
        await self.db.flush()
        return result.rowcount

    async def search(self, filters: JobSearchFilters) -> tuple[list[Job], int]:
        conditions: list = []
        needs_company_join = False

        if filters.search:
            pattern = f"%{filters.search}%"
            conditions.append(
                or_(
                    Job.title.ilike(pattern),
                    Job.description.ilike(pattern),
                    Company.name.ilike(pattern),
                )
            )
            needs_company_join = True

        if filters.company_id is not None:
            conditions.append(Job.company_id == filters.company_id)

        if filters.source is not None:
            conditions.append(Job.source == filters.source)

        if filters.employment_type is not None:
            conditions.append(Job.employment_type == filters.employment_type)

        if filters.experience_level is not None:
            conditions.append(Job.experience_level == filters.experience_level)

        if filters.is_active is not None:
            conditions.append(Job.is_active == filters.is_active)

        if filters.location:
            conditions.append(Job.location.ilike(f"%{filters.location}%"))

        if filters.salary_min is not None:
            conditions.append(Job.salary_min >= filters.salary_min)

        if filters.salary_max is not None:
            conditions.append(Job.salary_max <= filters.salary_max)

        if filters.posted_after is not None:
            conditions.append(Job.posted_at >= filters.posted_after)

        # Count query
        count_stmt = select(func.count()).select_from(Job)
        if needs_company_join:
            count_stmt = count_stmt.join(Company)
        if conditions:
            count_stmt = count_stmt.where(and_(*conditions))
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar()

        # Data query
        stmt = select(Job).options(selectinload(Job.company))
        if needs_company_join:
            stmt = stmt.join(Company)
        if conditions:
            stmt = stmt.where(and_(*conditions))

        # Sort
        if filters.sort:
            col = SORT_COLUMN_MAP[filters.sort]
            col = col.desc() if filters.order == "desc" else col.asc()
            stmt = stmt.order_by(col)

        # Pagination
        offset = (filters.page - 1) * filters.page_size
        stmt = stmt.offset(offset).limit(filters.page_size)

        result = await self.db.execute(stmt)
        items = list(result.scalars().all())

        return items, total

    async def stats(self) -> dict:
        total = await self.db.scalar(select(func.count()).select_from(Job)) or 0
        active = (
            await self.db.scalar(
                select(func.count()).select_from(Job).where(Job.is_active.is_(True))
            )
            or 0
        )

        async def group_counts(column) -> dict[str, int]:
            rows = await self.db.execute(
                select(column, func.count()).where(column.is_not(None)).group_by(column)
            )
            return {str(key): count for key, count in rows.all()}

        salary_row = (
            await self.db.execute(
                select(
                    func.min(Job.salary_min),
                    func.avg((Job.salary_min + Job.salary_max) / 2),
                    func.max(Job.salary_max),
                )
            )
        ).one()
        salary_count = (
            await self.db.scalar(
                select(func.count())
                .select_from(Job)
                .where(or_(Job.salary_min.is_not(None), Job.salary_max.is_not(None)))
            )
            or 0
        )

        top_rows = await self.db.execute(
            select(Company.name, func.count(Job.id).label("job_count"))
            .join(Job, Job.company_id == Company.id)
            .group_by(Company.name)
            .order_by(func.count(Job.id).desc())
            .limit(10)
        )
        top_companies = [
            {"name": name, "job_count": count} for name, count in top_rows.all()
        ]

        since = datetime.now(timezone.utc) - timedelta(days=30)
        recent = (
            await self.db.scalar(
                select(func.count()).select_from(Job).where(Job.posted_at >= since)
            )
            or 0
        )

        return {
            "total_jobs": total,
            "active_jobs": active,
            "jobs_by_source": await group_counts(Job.source),
            "jobs_by_experience_level": await group_counts(Job.experience_level),
            "jobs_by_employment_type": await group_counts(Job.employment_type),
            "salary": {
                "min": salary_row[0],
                "avg": salary_row[1],
                "max": salary_row[2],
                "count": salary_count,
            },
            "top_companies": top_companies,
            "posted_last_30_days": recent,
        }
