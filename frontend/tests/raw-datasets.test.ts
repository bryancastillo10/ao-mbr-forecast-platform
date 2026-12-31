import { afterEach, expect, test } from 'bun:test'
import { QueryClient } from '@tanstack/react-query'
import { assemblyJobOptions, decodeAssemblyJob, submitRawDataset } from '../src/features/preparation/api/raw-datasets'
import { advanceRun } from '../src/features/preparation/advance-run'
import { usePreparationStore } from '../src/lib/zustand/preparation-store'
import type { Job } from '../src/features/data/api/extractions'
import en from '../src/lib/i18n/locales/en.json'
import zhTW from '../src/lib/i18n/locales/zh-TW.json'

const originalFetch = globalThis.fetch
afterEach(() => { globalThis.fetch = originalFetch; usePreparationStore.getState().reset() })
const id = '12345678-1234-1234-1234-123456789abc'
const parent = '00000000-0000-0000-0000-000000000001'
const dataset = '00000000-0000-0000-0000-000000000002'
const source = { connection_id: 'demo-source', mapping_id: 'demo-sensors', mapping_revision: '1' }
const request = { ...source, parameter_id: 'A1_Qin', start: '2026-04-01T00:00:00', end: '2026-04-01T00:10:00' }
const result = {
  dataset_id: dataset, stage: 'raw', contract_version: '1', policy_version: 'raw-union-v1', row_count: 2,
  parents: [{ dataset_id: parent }], parameters: [{ parameter_id: request.parameter_id, alias: 'A1_Qin', unit: null }],
}
const completed = { job_id: id, kind: 'raw_dataset_assembly', status: 'completed', result, error: null }
const extraction: Job = { job_id: id, status: 'completed', error: null, result: {
  ...source, dataset_id: parent, parameter_id: request.parameter_id, engine: 'sqlite', synthetic: true, unit: null,
  coverage: { row_count: 2, null_count: 1, non_null_count: 1, first_datetime: request.start, last_datetime: request.end },
  preview: { columns: ['datetime', 'A1_Qin'], rows: [], truncated: true, limit: 20 },
} }
function polling() {
  const store = usePreparationStore.getState()
  store.update(store.run!, { status: 'polling', jobId: id })
  return usePreparationStore.getState().run!
}

test('submits ordered parent IDs and fetches only the accepted assembly job with cancellation', async () => {
  const controller = new AbortController()
  const calls: string[] = []
  globalThis.fetch = (async (url, options) => {
    calls.push(String(url))
    if (options?.method === 'POST') {
      expect(JSON.parse(options.body as string)).toEqual({ dataset_ids: [parent] })
      return Response.json({ job_id: id, status: 'queued', status_url: `/api/v1/jobs/${id}` }, { status: 202 })
    }
    expect(options?.signal).toBe(controller.signal)
    return Response.json(completed)
  }) as typeof fetch
  const accepted = await submitRawDataset([parent])
  const options = assemblyJobOptions(accepted.job_id)
  const job = await options.queryFn!({ signal: controller.signal } as never)
  expect(job.result?.dataset_id).toBe(dataset)
  expect(calls).toEqual(['http://127.0.0.1:8000/api/v1/raw-datasets', `http://127.0.0.1:8000/api/v1/jobs/${id}`])
})

test('polls active assembly jobs but stops at every terminal state and pauses on errors', () => {
  const client = new QueryClient()
  const options = assemblyJobOptions(id)
  const query = client.getQueryCache().build(client, options)
  const interval = options.refetchInterval as (q: typeof query) => number | false
  expect(interval(query)).toBe(1000)
  for (const status of ['queued', 'running', 'completed', 'failed', 'interrupted'] as const) {
    query.setData(decodeAssemblyJob({ ...completed, status, result: status === 'completed' ? result : null,
      error: status === 'failed' || status === 'interrupted' ? { code: 'raw_dataset_assembly_interrupted' } : null }))
    expect(interval(query)).toBe(status === 'queued' || status === 'running' ? 1000 : false)
  }
  query.setState({ status: 'error' })
  expect(interval(query)).toBe(false)
  expect(options.retry).toBe(false)
  expect(assemblyJobOptions(null).enabled).toBe(false)
  client.clear()
})

test('stores the cleaning dataset ID only after matching assembly completion', () => {
  usePreparationStore.getState().begin([request])
  advanceRun(polling(), extraction)
  expect(usePreparationStore.getState().run?.parents).toEqual([parent])
  expect(usePreparationStore.getState().run?.phase).toBe('assembly')
  expect(usePreparationStore.getState().selectedRawDatasetId).toBeNull()
  advanceRun(polling(), decodeAssemblyJob(completed))
  expect(usePreparationStore.getState().selectedRawDatasetId).toBe(dataset)
  expect(usePreparationStore.getState().run?.status).toBe('completed')
  usePreparationStore.getState().begin([request])
  expect(usePreparationStore.getState().selectedRawDatasetId).toBeNull()
})

test('retries a failed parameter without discarding successful parents or changing frozen inputs', () => {
  const second = { ...request, parameter_id: 'A1_A_DO' }
  usePreparationStore.getState().begin([request, second])
  advanceRun(polling(), extraction)
  advanceRun(polling(), { job_id: id, status: 'failed', result: null, error: { code: 'no_source_data' } })
  expect(usePreparationStore.getState().selectedRawDatasetId).toBeNull()
  usePreparationStore.getState().retry()
  const run = usePreparationStore.getState().run!
  expect(run.parents).toEqual([parent])
  expect(run.requests[run.parents.length]).toEqual(second)
  expect(run.status).toBe('ready')
  expect(run.jobId).toBeNull()
})

test('ignores late jobs and callbacks from replaced runs and rejects mismatched parents', () => {
  usePreparationStore.getState().begin([request])
  const old = polling()
  usePreparationStore.getState().reset()
  usePreparationStore.getState().begin([request])
  usePreparationStore.getState().update(old, { jobId: id, status: 'polling' })
  advanceRun(old, extraction)
  expect(usePreparationStore.getState().run?.parents).toEqual([])
  advanceRun(polling(), extraction)
  advanceRun(polling(), decodeAssemblyJob({ ...completed, result: { ...result, parents: [{ dataset_id: dataset }] } }))
  expect(usePreparationStore.getState().run?.errorCode).toBe('invalid_response')
  expect(usePreparationStore.getState().selectedRawDatasetId).toBeNull()
})

test('assembly interruptions retain parent IDs for a new submission', () => {
  usePreparationStore.getState().begin([request])
  advanceRun(polling(), extraction)
  advanceRun(polling(), decodeAssemblyJob({ ...completed, status: 'interrupted', result: null, error: { code: 'raw_dataset_assembly_interrupted' } }))
  usePreparationStore.getState().retry()
  expect(usePreparationStore.getState().run).toMatchObject({ phase: 'assembly', parents: [parent], status: 'ready' })
  expect(usePreparationStore.getState().selectedRawDatasetId).toBeNull()
})

test('rejects malformed, wrong-kind and mismatched job responses', async () => {
  for (const malformed of [
    { ...completed, kind: 'extraction' }, { ...completed, result: null },
    { ...completed, result: { ...result, dataset_id: 'invalid' } },
    { ...completed, result: { ...result, row_count: -1 } },
    { ...completed, status: 'running' },
  ]) expect(() => decodeAssemblyJob(malformed)).toThrow()
  globalThis.fetch = (async () => Response.json({ ...completed, job_id: parent })) as typeof fetch
  const client = new QueryClient()
  await expect(client.fetchQuery(assemblyJobOptions(id))).rejects.toMatchObject({ code: 'invalid_response' })
  client.clear()
})

test('assembly submission errors make one request without automatically retrying', async () => {
  let calls = 0
  globalThis.fetch = (async () => { calls++; return Response.json({ error: { code: 'raw_dataset_queue_full' } }, { status: 503 }) }) as typeof fetch
  await expect(submitRawDataset([parent])).rejects.toMatchObject({ code: 'raw_dataset_queue_full' })
  expect(calls).toBe(1)
})

test('preparation labels, assembly errors and phases have matching translation keys', () => {
  expect(Object.keys(en.rawDataset).sort()).toEqual(Object.keys(zhTW.rawDataset).sort())
  expect(Object.keys(en.rawDataset.errors).sort()).toEqual(Object.keys(zhTW.rawDataset.errors).sort())
  expect(Object.keys(en.rawDataset.phase).sort()).toEqual(Object.keys(zhTW.rawDataset.phase).sort())
})
