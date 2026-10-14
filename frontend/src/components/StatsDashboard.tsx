import { useStats } from '../hooks/useStats'
import {
  EMPLOYMENT_TYPE_LABELS,
  EXPERIENCE_LEVEL_LABELS,
  SOURCE_LABELS,
} from '../lib/labels'
import { StatsBarChart, type StatsEntry } from './StatsBarChart'

function toEntries(
  counts: Record<string, number>,
  labels: Record<string, string>,
): StatsEntry[] {
  return Object.entries(counts)
    .map(([key, value]) => ({ label: labels[key] ?? key, value }))
    .sort((a, b) => b.value - a.value)
}

function formatSalary(value: string | null): string {
  if (value === null) {
    return '—'
  }
  return new Intl.NumberFormat('es-CL', {
    maximumFractionDigits: 0,
  }).format(Number(value))
}

export function StatsDashboard() {
  const { data, loading, error, reload } = useStats()

  if (loading) {
    return <p className="job-list-status">Cargando estadísticas...</p>
  }

  if (error) {
    return (
      <div className="job-list-status job-list-error">
        <p>{error}</p>
        <button type="button" className="button-secondary" onClick={reload}>
          Reintentar
        </button>
      </div>
    )
  }

  if (!data) {
    return null
  }

  return (
    <section className="stats">
      <div className="stats-cards">
        <div className="stats-card">
          <span className="stats-card-value">{data.active_jobs}</span>
          <span className="stats-card-label">Ofertas activas</span>
        </div>
        <div className="stats-card">
          <span className="stats-card-value">{data.total_jobs}</span>
          <span className="stats-card-label">Ofertas totales</span>
        </div>
        <div className="stats-card">
          <span className="stats-card-value">{data.posted_last_30_days}</span>
          <span className="stats-card-label">Publicadas (30 días)</span>
        </div>
        <div className="stats-card">
          <span className="stats-card-value">{formatSalary(data.salary.avg)}</span>
          <span className="stats-card-label">Salario promedio</span>
        </div>
      </div>

      <p className="stats-salary">
        Salario: mín {formatSalary(data.salary.min)} · máx{' '}
        {formatSalary(data.salary.max)} · {data.salary.count} ofertas con salario
      </p>

      <StatsBarChart
        title="Por fuente"
        entries={toEntries(data.jobs_by_source, SOURCE_LABELS)}
      />
      <StatsBarChart
        title="Por experiencia"
        entries={toEntries(data.jobs_by_experience_level, EXPERIENCE_LEVEL_LABELS)}
      />
      <StatsBarChart
        title="Por tipo de empleo"
        entries={toEntries(data.jobs_by_employment_type, EMPLOYMENT_TYPE_LABELS)}
      />
      <StatsBarChart
        title="Empresas con más ofertas"
        entries={data.top_companies.map((company) => ({
          label: company.name,
          value: company.job_count,
        }))}
      />
    </section>
  )
}
