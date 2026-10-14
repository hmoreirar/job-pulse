import type { Job, JobListResponse } from '../types/job'

export function makeJob(overrides: Partial<Job> = {}): Job {
  return {
    id: 'job-1',
    company_id: 'company-1',
    company_name: 'Empresa Tech',
    title: 'Desarrollador Python',
    description: 'Descripción',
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
