import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import App from './App'
import { useJobs } from './hooks/useJobs'
import { useStats } from './hooks/useStats'
import { makeResponse, makeStats } from './test/fixtures'

vi.mock('./hooks/useJobs', () => ({
  useJobs: vi.fn(),
}))

vi.mock('./hooks/useStats', () => ({
  useStats: vi.fn(),
}))

const useJobsMock = vi.mocked(useJobs)
const useStatsMock = vi.mocked(useStats)

describe('App', () => {
  beforeEach(() => {
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
    useJobsMock.mockReturnValue({
      data: makeResponse(),
      loading: false,
      error: null,
      reload: () => {},
    })
    useStatsMock.mockReturnValue({
      data: makeStats(),
      loading: false,
      error: null,
      reload: () => {},
    })
  })

  it('navigates from the list to the detail and back', () => {
    render(<App />)

    fireEvent.click(
      screen.getByRole('button', { name: 'Desarrollador Python' }),
    )
    expect(screen.getByText('Volver a resultados')).toBeDefined()
    expect(screen.getByText('Descripción')).toBeDefined()

    fireEvent.click(screen.getByRole('button', { name: 'Volver a resultados' }))
    expect(screen.getByRole('button', { name: 'Desarrollador Python' })).toBeDefined()
  })

  it('switches to the stats tab and back', () => {
    render(<App />)

    fireEvent.click(screen.getByRole('button', { name: 'Estadísticas' }))
    expect(screen.getByText('Ofertas activas')).toBeDefined()

    fireEvent.click(screen.getByRole('button', { name: 'Ofertas' }))
    expect(
      screen.getByPlaceholderText('Buscar por título, descripción o empresa...'),
    ).toBeDefined()
  })
})
