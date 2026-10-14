import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { JobCard } from './JobCard'
import { makeJob } from '../test/fixtures'

describe('JobCard', () => {
  it('renders job data and links to the source', () => {
    render(<JobCard job={makeJob()} />)

    expect(screen.getByText('Desarrollador Python')).toBeDefined()
    expect(screen.getByText('Empresa Tech')).toBeDefined()
    const link = screen.getByRole('link', { name: 'Ver oferta original' })
    expect(link.getAttribute('href')).toBe('https://x.test/jobs/1')
  })

  it('falls back when company and date are missing', () => {
    render(
      <JobCard
        job={makeJob({
          company_name: null,
          posted_at: null,
          source_url: null,
          location: null,
        })}
      />,
    )

    expect(screen.getByText('Empresa desconocida')).toBeDefined()
    expect(screen.getByText('Fecha desconocida')).toBeDefined()
    expect(screen.queryByRole('link')).toBeNull()
  })

  it('formats salary ranges', () => {
    render(<JobCard job={makeJob({ salary_min: '1000', salary_max: null })} />)
    expect(screen.getByText(/1[.,]000 USD/)).toBeDefined()
  })
})
