import { useCallback, useEffect, useState } from 'react'

import { getStats } from '../api/stats'
import type { JobStatsResponse } from '../types/stats'

interface UseStatsResult {
  data: JobStatsResponse | null
  loading: boolean
  error: string | null
  reload: () => void
}

export function useStats(): UseStatsResult {
  const [data, setData] = useState<JobStatsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [tick, setTick] = useState(0)

  const reload = useCallback(() => setTick((t) => t + 1), [])

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)

    getStats()
      .then((result) => {
        if (!cancelled) {
          setData(result)
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Error desconocido')
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [tick])

  return { data, loading, error, reload }
}
