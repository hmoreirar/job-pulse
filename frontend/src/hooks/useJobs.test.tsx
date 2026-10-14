import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { listJobs } from '../api/jobs'
import { useJobs } from './useJobs'
import type { JobFilters, JobListResponse } from '../types/job'
import { makeJob, makeResponse } from '../test/fixtures'

vi.mock('../api/jobs', () => ({
  listJobs: vi.fn(),
}))

const listJobsMock = vi.mocked(listJobs)

describe('useJobs', () => {
  beforeEach(() => {
    listJobsMock.mockReset()
  })

  it('starts loading and resolves data', async () => {
    listJobsMock.mockResolvedValue(makeResponse())

    const { result } = renderHook(() => useJobs({ page: 1 }))

    expect(result.current.loading).toBe(true)
    await waitFor(() => expect(result.current.data).not.toBeNull())
    expect(result.current.loading).toBe(false)
    expect(result.current.error).toBeNull()
  })

  it('reports request errors', async () => {
    listJobsMock.mockRejectedValue(new Error('Fallo de red'))

    const { result } = renderHook(() => useJobs({ page: 1 }))

    await waitFor(() => expect(result.current.error).toBe('Fallo de red'))
    expect(result.current.loading).toBe(false)
  })

  it('reports unknown errors with a generic message', async () => {
    listJobsMock.mockRejectedValue('boom')

    const { result } = renderHook(() => useJobs({ page: 1 }))

    await waitFor(() => expect(result.current.error).toBe('Error desconocido'))
  })

  it('refetches when filters change', async () => {
    listJobsMock.mockResolvedValue(makeResponse())

    const { rerender } = renderHook(
      ({ filters }: { filters: JobFilters }) => useJobs(filters),
      { initialProps: { filters: { page: 1 } as JobFilters } },
    )

    await waitFor(() => expect(listJobsMock).toHaveBeenCalledTimes(1))
    rerender({ filters: { page: 2 } })
    await waitFor(() => expect(listJobsMock).toHaveBeenCalledTimes(2))
    expect(listJobsMock).toHaveBeenLastCalledWith({ page: 2 })
  })

  it('reloads on demand', async () => {
    listJobsMock.mockResolvedValue(makeResponse())

    const { result } = renderHook(() => useJobs({ page: 1 }))
    await waitFor(() => expect(result.current.data).not.toBeNull())

    act(() => result.current.reload())
    await waitFor(() => expect(listJobsMock).toHaveBeenCalledTimes(2))
  })

  it('ignores stale responses after filters change', async () => {
    const stale = makeResponse({
      items: [makeJob({ id: 'stale', title: 'Stale' })],
    })
    const fresh = makeResponse({
      items: [makeJob({ id: 'fresh', title: 'Fresh' })],
    })

    let resolveStale: (value: JobListResponse) => void = () => {}
    const staleCall = new Promise<JobListResponse>((resolve) => {
      resolveStale = resolve
    })
    listJobsMock.mockReturnValueOnce(staleCall).mockResolvedValueOnce(fresh)

    const { result, rerender } = renderHook(
      ({ filters }: { filters: JobFilters }) => useJobs(filters),
      { initialProps: { filters: { page: 1 } as JobFilters } },
    )

    rerender({ filters: { page: 2 } })
    await waitFor(() => expect(result.current.data).toEqual(fresh))

    act(() => resolveStale(stale))
    await new Promise((resolve) => setTimeout(resolve, 0))

    expect(result.current.data).toEqual(fresh)
  })
})
