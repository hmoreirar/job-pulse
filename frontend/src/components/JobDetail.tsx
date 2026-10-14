import type { Job } from '../types/job'
import { SOURCE_LABELS } from '../lib/labels'
import { JobMeta } from './JobMeta'

interface JobDetailProps {
  job: Job
  onBack: () => void
}

export function JobDetail({ job, onBack }: JobDetailProps) {
  return (
    <article className="job-detail">
      <button type="button" className="button-secondary" onClick={onBack}>
        Volver a resultados
      </button>

      <header className="job-detail-header">
        <h2 className="job-detail-title">{job.title}</h2>
        <span className="job-card-source">{SOURCE_LABELS[job.source]}</span>
      </header>

      <p className="job-card-company">{job.company_name ?? 'Empresa desconocida'}</p>

      <JobMeta job={job} />

      {job.description && (
        <section className="job-detail-description">
          <h3>Descripción</h3>
          <p>{job.description}</p>
        </section>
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
