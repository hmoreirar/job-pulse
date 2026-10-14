from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.models.company import Company
from app.repositories.base import RepositoryBase
from app.schemas.company import CompanyCreate, CompanyUpdate


class CompanyRepository(RepositoryBase[Company, CompanyCreate, CompanyUpdate]):
    async def get_by_name(self, name: str) -> Company | None:
        stmt = select(Company).where(Company.name == name)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create_by_name(self, name: str) -> Company:
        stmt = (
            pg_insert(Company)
            .values(name=name)
            .on_conflict_do_nothing(index_elements=["name"])
            .returning(Company)
        )
        result = await self.db.execute(stmt)
        created = result.scalar_one_or_none()
        if created is not None:
            return created
        company = await self.get_by_name(name)
        if company is None:
            raise LookupError(f"Company not found after upsert: {name}")
        return company

    async def search_by_name(self, name: str, limit: int = 10) -> list[Company]:
        stmt = select(Company).where(Company.name.ilike(f"%{name}%")).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
