from fastapi import APIRouter, Depends

from app.api.v1.deps import get_job_repo
from app.repositories.job import JobRepository
from app.schemas.stats import JobStatsResponse

router = APIRouter()


@router.get("", response_model=JobStatsResponse)
async def job_stats(repo: JobRepository = Depends(get_job_repo)):
    data = await repo.stats()
    return JobStatsResponse(**data)
