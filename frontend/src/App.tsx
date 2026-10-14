import { useState } from 'react'

import { JobDetail } from './components/JobDetail'
import { JobFilters } from './components/JobFilters'
import { JobList } from './components/JobList'
import { StatsDashboard } from './components/StatsDashboard'
import { useJobs } from './hooks/useJobs'
import type { Job, JobFilters as JobFiltersType } from './types/job'

const PAGE_SIZE = 20

type View = { name: 'list' } | { name: 'detail'; job: Job }

export default function App() {
  const [filters, setFilters] = useState<JobFiltersType>({
    page: 1,
    page_size: PAGE_SIZE,
    order: 'desc',
    sort: 'posted_at',
  })
  const [tab, setTab] = useState<'jobs' | 'stats'>('jobs')
  const [view, setView] = useState<View>({ name: 'list' })

  const { data, loading, error, reload } = useJobs(filters)

  const handlePageChange = (page: number) => {
    setFilters((current) => ({ ...current, page }))
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const openDetail = (job: Job) => {
    setView({ name: 'detail', job })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1 className="app-title">JobPulse</h1>
        <p className="app-subtitle">Inteligencia del mercado laboral</p>
      </header>

      <nav className="app-tabs">
        <button
          type="button"
          className={`app-tab${tab === 'jobs' ? ' app-tab-active' : ''}`}
          onClick={() => setTab('jobs')}
        >
          Ofertas
        </button>
        <button
          type="button"
          className={`app-tab${tab === 'stats' ? ' app-tab-active' : ''}`}
          onClick={() => setTab('stats')}
        >
          Estadísticas
        </button>
      </nav>

      <main className="app-main">
        {tab === 'stats' ? (
          <StatsDashboard />
        ) : view.name === 'detail' ? (
          <JobDetail job={view.job} onBack={() => setView({ name: 'list' })} />
        ) : (
          <>
            <JobFilters filters={filters} onChange={setFilters} />
            <JobList
              data={data}
              loading={loading}
              error={error}
              onPageChange={handlePageChange}
              onSelect={openDetail}
              onRetry={reload}
            />
          </>
        )}
      </main>
    </div>
  )
}
