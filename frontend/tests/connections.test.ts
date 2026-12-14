import { afterEach, expect, test } from 'bun:test'
import { decodeConnection, testConnection } from '../src/features/data/api/connections'

const originalFetch = globalThis.fetch
afterEach(() => { globalThis.fetch = originalFetch })

const success = {
  connection_id: 'demo-source', engine: 'sqlite', status: 'connected',
  checks: { database_access: 'passed', source_read: 'passed' },
}

test('connection test sends default or named profile without credentials', async () => {
  const bodies: unknown[] = []
  globalThis.fetch = (async (url, options) => {
    expect(String(url)).toEndWith('/api/v1/connections')
    expect(options?.method).toBe('POST')
    expect(options?.credentials).toBe('omit')
    bodies.push(JSON.parse(options?.body as string))
    return Response.json(success)
  }) as typeof fetch
  expect(await testConnection('')).toEqual(success)
  expect(await testConnection('demo-source')).toEqual(success)
  expect(bodies).toEqual([{}, { connection_id: 'demo-source' }])
})

test('accepts both engines and rejects incomplete or failed checks', () => {
  expect(decodeConnection({ ...success, engine: 'sqlserver' }).engine).toBe('sqlserver')
  for (const data of [null, {}, { ...success, engine: 'other' },
    { ...success, checks: { database_access: 'passed' } },
    { ...success, checks: { database_access: 'passed', source_read: 'failed' } }]) {
    expect(() => decodeConnection(data)).toThrow()
  }
})

test('connection failures preserve safe codes and do not retry', async () => {
  let calls = 0
  globalThis.fetch = (async () => {
    calls++
    return Response.json({ error: { code: 'connection_profile_not_found' } }, { status: 404 })
  }) as typeof fetch
  await expect(testConnection('missing')).rejects.toMatchObject({ status: 404, code: 'connection_profile_not_found' })
  expect(calls).toBe(1)
})
