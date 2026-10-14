import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { JobDetail } from './JobDetail'
import { makeJob } from '../test/fixtures'

describe('JobDetail', () => {
  it('renders the full job', () => {
    render(<JobDetail job={makeJob()} onBack={() => {}} />)

    expect(screen.getByText('Desarrollador Python')).toBeDefined()
    expect(screen.getByText('Descripción')).toBeDefined()
    const link = screen.getByRole('link', { name: 'Ver oferta original' })
    expect(link.getAttribute('href')).toBe('https://x.test/jobs/1')
  })

  it('emits the back action', () => {
    const onBack = vi.fn()
    render(<JobDetail job={makeJob()} onBack={onBack} />)

    fireEvent.click(screen.getByRole('button', { name: 'Volver a resultados' }))
    expect(onBack).toHaveBeenCalled()
  })

  it('falls back when company is missing and hides empty sections', () => {
    render(
      <JobDetail
        job={makeJob({ company_name: null, description: null, source_url: null })}
        onBack={() => {}}
      />,
    )

    expect(screen.getByText('Empresa desconocida')).toBeDefined()
    expect(screen.queryByText('Descripción')).toBeNull()
    expect(screen.queryByRole('link')).toBeNull()
  })
})
