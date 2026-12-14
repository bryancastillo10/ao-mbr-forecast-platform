import { apiRequest } from '@/lib/api/client'

export type Selection = { connection_id: string; mapping_id: string; mapping_revision: string }
export type ExtractionRequest = Selection & { parameter_id: string; start: string; end: string }
export type Parameter = { parameter_id: string; alias: string; description: string; unit: string | null }
export type Catalog = Selection & { mapping_hash: string; parameters: Parameter[] }
export type Accepted = { job_id: string; status: 'queued'; status_url: string }
export type Result = Selection & {
  dataset_id: string; parameter_id: string; engine: 'sqlite' | 'sqlserver'; synthetic: boolean
  unit: string | null
  coverage: { row_count: number; null_count: number; non_null_count: number; first_datetime: string; last_datetime: string }
  preview: { columns: string[]; rows: Record<string, string | number | null>[]; truncated: boolean; limit: number }
}
export type Job = { job_id: string; status: 'queued' | 'running' | 'completed' | 'failed' | 'interrupted'; result: Result | null; error: { code: string } | null }

function object(value: unknown): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) throw new Error('Invalid response')
  return value as Record<string, unknown>
}
function string(value: unknown): string {
  if (typeof value !== 'string') throw new Error('Invalid response')
  return value
}
function count(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0) throw new Error('Invalid response')
  return value
}
function boolean(value: unknown): boolean {
  if (typeof value !== 'boolean') throw new Error('Invalid response')
  return value
}
function selection(data: Record<string, unknown>): Selection {
  return { connection_id: string(data.connection_id), mapping_id: string(data.mapping_id), mapping_revision: string(data.mapping_revision) }
}
export function decodeCatalog(value: unknown): Catalog {
  const data = object(value)
  if (!Array.isArray(data.parameters)) throw new Error('Invalid response')
  return { ...selection(data), mapping_hash: string(data.mapping_hash), parameters: data.parameters.map((value) => {
    const p = object(value)
    return { parameter_id: string(p.parameter_id), alias: string(p.alias), description: string(p.description), unit: p.unit === null ? null : string(p.unit) }
  }) }
}
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
export function decodeAccepted(value: unknown): Accepted {
  const data = object(value)
  const id = string(data.job_id)
  if (!uuid.test(id) || data.status !== 'queued' || data.status_url !== `/api/v1/jobs/${id}`) throw new Error('Invalid response')
  return { job_id: id, status: 'queued', status_url: data.status_url }
}
export function decodeJob(value: unknown): Job {
  const data = object(value)
  const id = string(data.job_id)
  if (!uuid.test(id) || data.kind !== 'extraction' || !['queued', 'running', 'completed', 'failed', 'interrupted'].includes(string(data.status))) throw new Error('Invalid response')
  let result: Result | null = null
  if (data.status === 'completed') {
    const r = object(data.result), c = object(r.coverage), p = object(r.preview)
    if (r.engine !== 'sqlite' && r.engine !== 'sqlserver') throw new Error('Invalid response')
    if (!Array.isArray(p.columns) || !Array.isArray(p.rows) || r.stage !== 'raw' || r.contract_version !== '1') throw new Error('Invalid response')
    const columns = p.columns.map(string)
    result = {
      ...selection(r), dataset_id: string(r.dataset_id), parameter_id: string(r.parameter_id),
      engine: r.engine, synthetic: boolean(r.synthetic), unit: r.unit === null ? null : string(r.unit),
      coverage: { row_count: count(c.row_count), null_count: count(c.null_count), non_null_count: count(c.non_null_count), first_datetime: string(c.first_datetime), last_datetime: string(c.last_datetime) },
      preview: { columns, truncated: boolean(p.truncated), limit: count(p.limit), rows: p.rows.map((value) => {
        const row = object(value)
        return Object.fromEntries(columns.map((column) => {
          const cell = row[column]
          if (cell !== null && typeof cell !== 'string' && !(typeof cell === 'number' && Number.isFinite(cell))) throw new Error('Invalid response')
          return [column, cell as string | number | null]
        }))
      }) },
    }
  } else if (data.result !== null) throw new Error('Invalid response')
  const error = data.error === null ? null : { code: string(object(data.error).code) }
  return { job_id: id, status: data.status as Job['status'], result, error }
}

// datetime-local omits seconds for whole minutes. Preserve local clock values; never use UTC conversion.
export function localDatetime(value: string): string {
  return /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value) ? `${value}:00` : value
}
export function isActiveJob(status?: Job['status']): boolean {
  return status === 'queued' || status === 'running'
}
export function getParameters(selected: Selection, signal?: AbortSignal) {
  return apiRequest(`/api/v1/parameters?${new URLSearchParams(selected)}`, (value) => {
    const catalog = decodeCatalog(value)
    if (catalog.connection_id !== selected.connection_id || catalog.mapping_id !== selected.mapping_id || catalog.mapping_revision !== selected.mapping_revision) throw new Error('Invalid response')
    return catalog
  }, { signal })
}
export function submitExtraction(request: ExtractionRequest) {
  return apiRequest('/api/v1/extractions', decodeAccepted, { method: 'POST', json: request })
}
export function getJob(id: string, signal?: AbortSignal) {
  return apiRequest(`/api/v1/jobs/${encodeURIComponent(id)}`, (value) => {
    const job = decodeJob(value)
    if (job.job_id !== id) throw new Error('Invalid response')
    return job
  }, { signal })
}
