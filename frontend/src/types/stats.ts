export interface SalaryStats {
  min: string | null
  avg: string | null
  max: string | null
  count: number
}

export interface CompanyJobs {
  name: string
  job_count: number
}

export interface JobStatsResponse {
  total_jobs: number
  active_jobs: number
  jobs_by_source: Record<string, number>
  jobs_by_experience_level: Record<string, number>
  jobs_by_employment_type: Record<string, number>
  salary: SalaryStats
  top_companies: CompanyJobs[]
  posted_last_30_days: number
}
