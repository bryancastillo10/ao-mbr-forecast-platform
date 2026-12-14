import { afterEach, expect, test } from 'bun:test'
import { decodeAccepted, decodeCatalog, decodeJob, getJob, getParameters, isActiveJob, localDatetime, submitExtraction } from '../src/features/data/api/extractions'
import en from '../src/lib/i18n/locales/en.json'
import zhTW from '../src/lib/i18n/locales/zh-TW.json'

const originalFetch = globalThis.fetch
afterEach(() => { globalThis.fetch = originalFetch })
const id = '12345678-1234-1234-1234-123456789abc'
const selected = { connection_id: 'demo-source', mapping_id: 'demo-sensors', mapping_revision: '1' }
const request = { ...selected, parameter_id: 'A1_Qin', start: '2026-04-01T00:00:00', end: '2026-04-01T00:10:00' }
const catalog = { ...selected, mapping_hash: 'hash', parameters: [{ parameter_id: 'A1_Qin', alias: 'A1_Qin', unit: null, description: 'Flow' }] }
const accepted = { job_id: id, status: 'queued', status_url: `/api/v1/jobs/${id}` }
const completed = {
  job_id: id, kind: 'extraction', status: 'completed', error: null,
  result: {
    ...selected, dataset_id: id, parameter_id: 'A1_Qin', engine: 'sqlite', synthetic: true, unit: null, stage: 'raw', contract_version: '1',
    coverage: { row_count: 2, null_count: 1, non_null_count: 1, first_datetime: request.start, last_datetime: request.end },
    preview: { columns: ['datetime', 'A1_Qin'], rows: [{ datetime: request.start, A1_Qin: 0 }, { datetime: request.end, A1_Qin: null }], truncated: false, limit: 20 },
  },
}

test('catalog request pins the selected mapping and forwards cancellation', async () => {
  const controller = new AbortController()
  globalThis.fetch = (async (url, options) => {
    const parsed = new URL(String(url))
    expect(parsed.pathname).toBe('/api/v1/parameters')
    expect(Object.fromEntries(parsed.searchParams)).toEqual(selected)
    expect(options?.signal).toBe(controller.signal)
    return Response.json(catalog)
  }) as typeof fetch
  expect(await getParameters(selected, controller.signal)).toEqual(catalog)
})

test('submits exact local inclusive bounds and polls only the returned job', async () => {
  const calls: string[] = []
  globalThis.fetch = (async (url, options) => {
    calls.push(String(url))
    if (options?.method === 'POST') {
      expect(JSON.parse(options.body as string)).toEqual(request)
      return Response.json(accepted, { status: 202 })
    }
    return Response.json(completed)
  }) as typeof fetch
  const queued = await submitExtraction(request)
  const job = await getJob(queued.job_id)
  expect(calls).toEqual(['http://127.0.0.1:8000/api/v1/extractions', `http://127.0.0.1:8000/api/v1/jobs/${id}`])
  expect(job.result?.preview.rows.map((r) => r.A1_Qin)).toEqual([0, null])
  expect(job.result?.synthetic).toBe(true)
})

test('active jobs poll and every terminal state stops polling', () => {
  expect(isActiveJob('queued')).toBe(true)
  expect(isActiveJob('running')).toBe(true)
  for (const status of ['completed', 'failed', 'interrupted'] as const) expect(isActiveJob(status)).toBe(false)
  const failed = decodeJob({ job_id: id, kind: 'extraction', status: 'failed', result: null, error: { code: 'no_source_data' } })
  expect(failed.error?.code).toBe('no_source_data')
})

test('normalizes minute inputs without shifting source local timestamps', () => {
  expect(localDatetime('2026-04-01T00:00')).toBe('2026-04-01T00:00:00')
  expect(localDatetime('2026-04-01T00:00:12')).toBe('2026-04-01T00:00:12')
})

test('rejects mismatched catalogs and job identities', async () => {
  globalThis.fetch = (async () => Response.json({ ...catalog, mapping_revision: '2' })) as typeof fetch
  await expect(getParameters(selected)).rejects.toMatchObject({ code: 'invalid_response' })
  globalThis.fetch = (async () => Response.json({ ...completed, job_id: '00000000-0000-0000-0000-000000000000' })) as typeof fetch
  await expect(getJob(id)).rejects.toMatchObject({ code: 'invalid_response' })
})

test('rejects malformed acceptance, catalog and preview responses', () => {
  expect(() => decodeAccepted({ ...accepted, status_url: 'https://other.example/jobs' })).toThrow()
  expect(() => decodeCatalog({ ...catalog, parameters: [null] })).toThrow()
  expect(() => decodeJob({ ...completed, result: null })).toThrow()
  expect(() => decodeJob({ ...completed, result: { ...completed.result, preview: { ...completed.result.preview, rows: [{ datetime: request.start }] } } })).toThrow()
})

test('failed submission is never retried automatically', async () => {
  let calls = 0
  globalThis.fetch = (async () => {
    calls++
    return Response.json({ error: { code: 'extraction_queue_full' } }, { status: 503 })
  }) as typeof fetch
  await expect(submitExtraction(request)).rejects.toMatchObject({ code: 'extraction_queue_full' })
  expect(calls).toBe(1)
})

test('extraction labels have matching translation keys', () => {
  expect(Object.keys(en.extraction).sort()).toEqual(Object.keys(zhTW.extraction).sort())
  expect(Object.keys(en.extraction.errors).sort()).toEqual(Object.keys(zhTW.extraction.errors).sort())
  expect(Object.keys(en.extraction.status).sort()).toEqual(Object.keys(zhTW.extraction.status).sort())
})
