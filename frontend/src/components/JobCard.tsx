import type { Job } from '../types/job'
import { SOURCE_LABELS } from '../lib/labels'
import { JobMeta } from './JobMeta'

interface JobCardProps {
  job: Job
  onSelect?: (job: Job) => void
}

export function JobCard({ job, onSelect }: JobCardProps) {
  return (
    <article className="job-card">
      <header className="job-card-header">
        <h3 className="job-card-title">
          {onSelect ? (
            <button
              type="button"
              className="job-card-title-button"
              onClick={() => onSelect(job)}
            >
              {job.title}
            </button>
          ) : (
            job.title
          )}
        </h3>
        <span className="job-card-source">{SOURCE_LABELS[job.source]}</span>
      </header>

      <p className="job-card-company">{job.company_name ?? 'Empresa desconocida'}</p>

      <JobMeta job={job} />

      {job.description && (
        <p className="job-card-description">{job.description}</p>
      )}

      {job.source_url && (
        <a
          className="job-card-link"
          href={job.source_url}
          target="_blank"
          rel="noreferrer"
        >
          Ver oferta original
        </a>
      )}
    </article>
  )
}
