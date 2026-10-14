import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, request } from './client'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('request', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('returns parsed json and builds the url', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)

    await expect(request('/jobs?page=1')).resolves.toEqual({ ok: true })
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/jobs?page=1', undefined)
  })

  it('throws ApiError with the detail from the body', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse({ detail: 'Job not found' }, 404)),
    )

    const failure = request('/jobs/1')
    await expect(failure).rejects.toBeInstanceOf(ApiError)
    await failure.catch((error: ApiError) => {
      expect(error.status).toBe(404)
      expect(error.message).toBe('Job not found')
    })
  })

  it('falls back to statusText when the body has no detail', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response('', { status: 500, statusText: 'Internal Error' })),
    )

    await expect(request('/jobs')).rejects.toMatchObject({
      status: 500,
      message: 'Internal Error',
    })
  })

  it('returns undefined for 204 responses', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(null, { status: 204 })),
    )

    await expect(request('/jobs/1')).resolves.toBeUndefined()
  })
})
