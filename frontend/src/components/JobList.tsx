import type { Job, JobListResponse } from '../types/job'
import { JobCard } from './JobCard'
import { Pagination } from './Pagination'

interface JobListProps {
  data: JobListResponse | null
  loading: boolean
  error: string | null
  onPageChange: (page: number) => void
  onSelect?: (job: Job) => void
  onRetry?: () => void
}

export function JobList({
  data,
  loading,
  error,
  onPageChange,
  onSelect,
  onRetry,
}: JobListProps) {
  if (loading) {
    return <p className="job-list-status">Cargando ofertas...</p>
  }

  if (error) {
    return (
      <div className="job-list-status job-list-error">
        <p>{error}</p>
        {onRetry && (
          <button type="button" className="button-secondary" onClick={onRetry}>
            Reintentar
          </button>
        )}
      </div>
    )
  }

  if (!data || data.items.length === 0) {
    return <p className="job-list-status">No se encontraron ofertas.</p>
  }

  return (
    <>
      <div className="job-list">
        {data.items.map((job) => (
          <JobCard key={job.id} job={job} onSelect={onSelect} />
        ))}
      </div>
      <Pagination
        page={data.page}
        pages={data.pages}
        total={data.total}
        onPageChange={onPageChange}
      />
    </>
  )
}
