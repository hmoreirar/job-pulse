import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { JobFilters as JobFiltersPanel } from './JobFilters'
import type { JobFilters } from '../types/job'

const baseFilters: JobFilters = {
  page: 3,
  page_size: 20,
  order: 'desc',
  sort: 'posted_at',
}

describe('JobFilters', () => {
  it('emits search changes and resets pagination', () => {
    const onChange = vi.fn()
    render(<JobFiltersPanel filters={baseFilters} onChange={onChange} />)

    fireEvent.change(
      screen.getByPlaceholderText('Buscar por título, descripción o empresa...'),
      { target: { value: 'python' } },
    )

    expect(onChange).toHaveBeenCalledWith({
      ...baseFilters,
      search: 'python',
      page: 1,
    })
  })

  it('emits location changes and resets pagination', () => {
    const onChange = vi.fn()
    render(<JobFiltersPanel filters={baseFilters} onChange={onChange} />)

    fireEvent.change(screen.getByPlaceholderText('Ubicación'), {
      target: { value: 'Remoto' },
    })

    expect(onChange).toHaveBeenCalledWith({
      ...baseFilters,
      location: 'Remoto',
      page: 1,
    })
  })

  it('emits select changes', () => {
    const onChange = vi.fn()
    render(<JobFiltersPanel filters={baseFilters} onChange={onChange} />)

    fireEvent.change(screen.getAllByRole('combobox')[0], {
      target: { value: 'getonboard' },
    })
    expect(onChange).toHaveBeenCalledWith({
      ...baseFilters,
      source: 'getonboard',
      page: 1,
    })

    fireEvent.change(screen.getAllByRole('combobox')[4], {
      target: { value: 'asc' },
    })
    expect(onChange).toHaveBeenCalledWith({
      ...baseFilters,
      order: 'asc',
      page: 1,
    })
  })
})
