import { request } from './client'
import type { JobStatsResponse } from '../types/stats'

export function getStats(): Promise<JobStatsResponse> {
  return request<JobStatsResponse>('/stats')
}
