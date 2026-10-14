import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { Pagination } from './Pagination'

describe('Pagination', () => {
  it('renders nothing with a single page', () => {
    const { container } = render(
      <Pagination page={1} pages={1} total={3} onPageChange={() => {}} />,
    )
    expect(container.firstChild).toBeNull()
  })

  it('shows every page and the total for short ranges', () => {
    render(<Pagination page={1} pages={3} total={45} onPageChange={() => {}} />)

    expect(screen.getByRole('button', { name: '1' })).toBeDefined()
    expect(screen.getByRole('button', { name: '3' })).toBeDefined()
    expect(screen.getByText('45 ofertas')).toBeDefined()
  })

  it('disables navigation at the edges', () => {
    render(<Pagination page={1} pages={2} total={30} onPageChange={() => {}} />)

    const previous = screen.getByRole('button', { name: 'Anterior' })
    const next = screen.getByRole('button', { name: 'Siguiente' })
    expect((previous as HTMLButtonElement).disabled).toBe(true)
    expect((next as HTMLButtonElement).disabled).toBe(false)
  })

  it('emits page changes', () => {
    const onPageChange = vi.fn()
    render(<Pagination page={2} pages={3} total={30} onPageChange={onPageChange} />)

    fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }))
    expect(onPageChange).toHaveBeenCalledWith(3)

    fireEvent.click(screen.getByRole('button', { name: 'Anterior' }))
    expect(onPageChange).toHaveBeenCalledWith(1)

    fireEvent.click(screen.getByRole('button', { name: '3' }))
    expect(onPageChange).toHaveBeenCalledWith(3)
  })

  it('collapses distant pages with an ellipsis', () => {
    render(<Pagination page={5} pages={10} total={100} onPageChange={() => {}} />)

    expect(screen.getAllByText('...')).toHaveLength(2)
    expect(screen.getByRole('button', { name: '10' })).toBeDefined()
    expect(screen.queryByRole('button', { name: '2' })).toBeNull()
  })
})
