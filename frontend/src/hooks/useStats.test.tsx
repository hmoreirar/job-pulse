import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { getStats } from '../api/stats'
import { useStats } from './useStats'
import { makeStats } from '../test/fixtures'

vi.mock('../api/stats', () => ({
  getStats: vi.fn(),
}))

const getStatsMock = vi.mocked(getStats)

describe('useStats', () => {
  beforeEach(() => {
    getStatsMock.mockReset()
  })

  it('loads stats', async () => {
    getStatsMock.mockResolvedValue(makeStats())

    const { result } = renderHook(() => useStats())

    expect(result.current.loading).toBe(true)
    await waitFor(() => expect(result.current.data).not.toBeNull())
    expect(result.current.loading).toBe(false)
    expect(result.current.error).toBeNull()
  })

  it('reports request errors', async () => {
    getStatsMock.mockRejectedValue(new Error('Fallo de red'))

    const { result } = renderHook(() => useStats())

    await waitFor(() => expect(result.current.error).toBe('Fallo de red'))
  })

  it('reloads on demand', async () => {
    getStatsMock.mockResolvedValue(makeStats())

    const { result } = renderHook(() => useStats())
    await waitFor(() => expect(result.current.data).not.toBeNull())

    act(() => result.current.reload())
    await waitFor(() => expect(getStatsMock).toHaveBeenCalledTimes(2))
  })
})
