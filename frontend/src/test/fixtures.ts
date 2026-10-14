import type { Job, JobListResponse } from '../types/job'
import type { JobStatsResponse } from '../types/stats'

export function makeJob(overrides: Partial<Job> = {}): Job {
  return {
    id: 'job-1',
    company_id: 'company-1',
    company_name: 'Empresa Tech',
    title: 'Desarrollador Python',
    description: 'Descripción del puesto',
    location: 'Remoto',
    salary_min: '1000',
    salary_max: '2000',
    currency: 'USD',
    employment_type: 'full_time',
    experience_level: 'mid',
    source: 'getonboard',
    external_id: 'ext-1',
    source_url: 'https://x.test/jobs/1',
    posted_at: '2026-01-01T00:00:00Z',
    scraped_at: '2026-01-02T00:00:00Z',
    is_active: true,
    created_at: '2026-01-02T00:00:00Z',
    updated_at: null,
    ...overrides,
  }
}

export function makeResponse(
  overrides: Partial<JobListResponse> = {},
): JobListResponse {
  return {
    items: [makeJob()],
    total: 1,
    page: 1,
    page_size: 20,
    pages: 1,
    ...overrides,
  }
}

export function makeStats(
  overrides: Partial<JobStatsResponse> = {},
): JobStatsResponse {
  return {
    total_jobs: 10,
    active_jobs: 8,
    jobs_by_source: { getonboard: 6, linkedin: 4 },
    jobs_by_experience_level: { mid: 5, senior: 5 },
    jobs_by_employment_type: { full_time: 10 },
    salary: { min: '1000.00', avg: '3000.00', max: '6000.00', count: 7 },
    top_companies: [{ name: 'Empresa Tech', job_count: 3 }],
    posted_last_30_days: 4,
    ...overrides,
  }
}
