import { queryOptions } from '@tanstack/react-query'
import { apiRequest } from '@/lib/api/client'

export type HealthResponse = { status: 'ok' }

export function healthQueryOptions() {
  return queryOptions({
    queryKey: ['health'],
    queryFn: ({ signal }) => apiRequest('/health', (data): HealthResponse => {
      if (typeof data !== 'object' || data === null || !('status' in data) || data.status !== 'ok') {
        throw new Error('Invalid health response')
      }
      return { status: 'ok' }
    }, { signal }),
  })
}
