from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.job import Job
from app.repositories.job import JobRepository


def get_job_repo(db: AsyncSession = Depends(get_db)) -> JobRepository:
    return JobRepository(Job, db)
