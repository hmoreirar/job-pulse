import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { JobList } from './JobList'
import { makeJob, makeResponse } from '../test/fixtures'

describe('JobList', () => {
  it('shows the loading state', () => {
    render(<JobList data={null} loading error={null} onPageChange={() => {}} />)
    expect(screen.getByText('Cargando ofertas...')).toBeDefined()
  })

  it('shows the error state', () => {
    render(
      <JobList data={null} loading={false} error="Fallo de red" onPageChange={() => {}} />,
    )
    expect(screen.getByText('Fallo de red')).toBeDefined()
  })

  it('shows the empty state', () => {
    render(
      <JobList
        data={makeResponse({ items: [], total: 0, pages: 0 })}
        loading={false}
        error={null}
        onPageChange={() => {}}
      />,
    )
    expect(screen.getByText('No se encontraron ofertas.')).toBeDefined()
  })

  it('renders jobs and pagination', () => {
    const onPageChange = vi.fn()
    render(
      <JobList
        data={makeResponse({ items: [makeJob()], total: 25, pages: 2 })}
        loading={false}
        error={null}
        onPageChange={onPageChange}
      />,
    )

    expect(screen.getByText('Desarrollador Python')).toBeDefined()
    fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }))
    expect(onPageChange).toHaveBeenCalledWith(2)
  })
})
