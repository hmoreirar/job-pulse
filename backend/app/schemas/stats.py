from decimal import Decimal

from pydantic import BaseModel


class SalaryStats(BaseModel):
    min: Decimal | None = None
    avg: Decimal | None = None
    max: Decimal | None = None
    count: int = 0


class CompanyJobs(BaseModel):
    name: str
    job_count: int


class JobStatsResponse(BaseModel):
    total_jobs: int
    active_jobs: int
    jobs_by_source: dict[str, int]
    jobs_by_experience_level: dict[str, int]
    jobs_by_employment_type: dict[str, int]
    salary: SalaryStats
    top_companies: list[CompanyJobs]
    posted_last_30_days: int
