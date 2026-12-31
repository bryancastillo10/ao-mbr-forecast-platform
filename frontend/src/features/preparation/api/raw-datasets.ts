import { queryOptions } from '@tanstack/react-query'
import { apiRequest } from '@/lib/api/client'
import { decodeAccepted, isActiveJob, type Job } from '@/features/data/api/extractions'

export type AssemblyResult = {
  dataset_id: string
  row_count: number
  parents: { dataset_id: string }[]
  parameters: { parameter_id: string; alias: string; unit: string | null }[]
}
export type AssemblyJob = Omit<Job, 'result'> & { result: AssemblyResult | null }

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Invalid response')
  return value as Record<string, unknown>
}
function string(value: unknown): string {
  if (typeof value !== 'string' || !value) throw new Error('Invalid response')
  return value
}
function uuid(value: unknown): string {
  const id = string(value)
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)) throw new Error('Invalid response')
  return id
}

export function decodeAssemblyJob(value: unknown): AssemblyJob {
  const data = object(value)
  const job_id = uuid(data.job_id)
  const status = string(data.status) as Job['status']
  if (data.kind !== 'raw_dataset_assembly' || !['queued', 'running', 'completed', 'failed', 'interrupted'].includes(status)) throw new Error('Invalid response')
  let result: AssemblyResult | null = null
  if (status === 'completed') {
    const r = object(data.result)
    if (r.stage !== 'raw' || r.contract_version !== '1' || r.policy_version !== 'raw-union-v1' ||
      !Number.isSafeInteger(r.row_count) || (r.row_count as number) < 0 ||
      !Array.isArray(r.parents) || !r.parents.length || !Array.isArray(r.parameters) || r.parameters.length !== r.parents.length) throw new Error('Invalid response')
    result = {
      dataset_id: uuid(r.dataset_id), row_count: r.row_count as number,
      parents: r.parents.map((p) => ({ dataset_id: uuid(object(p).dataset_id) })),
      parameters: r.parameters.map((value) => {
        const p = object(value)
        return { parameter_id: string(p.parameter_id), alias: string(p.alias), unit: p.unit === null ? null : string(p.unit) }
      }),
    }
  } else if (data.result !== null) throw new Error('Invalid response')
  const error = data.error === null ? null : { code: string(object(data.error).code) }
  if ((status === 'failed' || status === 'interrupted') !== (error !== null)) throw new Error('Invalid response')
  return { job_id, status, result, error }
}

export function submitRawDataset(datasetIds: string[]) {
  return apiRequest('/api/v1/raw-datasets', decodeAccepted, { method: 'POST', json: { dataset_ids: datasetIds } })
}

export function assemblyJobOptions(id: string | null) {
  return queryOptions({
    queryKey: ['raw-dataset-job', id],
    queryFn: ({ signal }) => apiRequest(`/api/v1/jobs/${encodeURIComponent(id!)}`, (value) => {
      const job = decodeAssemblyJob(value)
      if (job.job_id !== id) throw new Error('Invalid response')
      return job
    }, { signal }),
    enabled: id !== null,
    retry: false,
    staleTime: 0,
    refetchOnReconnect: false,
    refetchOnMount: false,
    refetchInterval: (query) => query.state.status !== 'error' && (!query.state.data || isActiveJob(query.state.data.status)) ? 1000 : false,
  })
}
