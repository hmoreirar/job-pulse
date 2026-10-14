import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { StatsDashboard } from './StatsDashboard'
import { useStats } from '../hooks/useStats'
import { makeStats } from '../test/fixtures'

vi.mock('../hooks/useStats', () => ({
  useStats: vi.fn(),
}))

const useStatsMock = vi.mocked(useStats)

describe('StatsDashboard', () => {
  beforeEach(() => {
    useStatsMock.mockReset()
  })

  it('shows the loading state', () => {
    useStatsMock.mockReturnValue({
      data: null,
      loading: true,
      error: null,
      reload: () => {},
    })

    render(<StatsDashboard />)
    expect(screen.getByText('Cargando estadísticas...')).toBeDefined()
  })

  it('shows the error state and can retry', () => {
    const reload = vi.fn()
    useStatsMock.mockReturnValue({
      data: null,
      loading: false,
      error: 'Fallo de red',
      reload,
    })

    render(<StatsDashboard />)
    expect(screen.getByText('Fallo de red')).toBeDefined()
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(reload).toHaveBeenCalled()
  })

  it('renders metric cards and charts', () => {
    useStatsMock.mockReturnValue({
      data: makeStats(),
      loading: false,
      error: null,
      reload: () => {},
    })

    render(<StatsDashboard />)

    expect(screen.getByText('Ofertas activas')).toBeDefined()
    expect(screen.getByText('8')).toBeDefined()
    expect(screen.getByText('Publicadas (30 días)')).toBeDefined()
    expect(screen.getByText('GetOnBoard')).toBeDefined()
    expect(screen.getByText('LinkedIn')).toBeDefined()
    expect(screen.getByText('Semi senior')).toBeDefined()
    expect(screen.getByText('Tiempo completo')).toBeDefined()
    expect(screen.getByText('Empresa Tech')).toBeDefined()
    expect(screen.getByText(/mín 1[.,]000/)).toBeDefined()
  })

  it('shows empty charts without data', () => {
    useStatsMock.mockReturnValue({
      data: makeStats({
        jobs_by_source: {},
        jobs_by_experience_level: {},
        jobs_by_employment_type: {},
        top_companies: [],
      }),
      loading: false,
      error: null,
      reload: () => {},
    })

    render(<StatsDashboard />)
    expect(screen.getAllByText('Sin datos')).toHaveLength(4)
  })
})
