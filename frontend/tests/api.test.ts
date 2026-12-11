import { afterEach, expect, test } from 'bun:test'
import { apiRequest, ApiError } from '../src/lib/api/client'
import { queryClient } from '../src/lib/react-query/query-client'

const originalFetch = globalThis.fetch
afterEach(() => {
  globalThis.fetch = originalFetch
  queryClient.clear()
})

function respond(response: Response) {
  globalThis.fetch = (async () => response) as typeof fetch
}

test('sends JSON with caller headers and signal to the backend origin', async () => {
  const controller = new AbortController()
  let calls = 0
  globalThis.fetch = (async (url, options) => {
    calls++
    expect(url).toBe('http://127.0.0.1:8000/api/v1/connections')
    expect(options?.method).toBe('POST')
    expect(options?.body).toBe('{}')
    expect(options?.signal).toBe(controller.signal)
    expect(options?.credentials).toBe('omit')
    const headers = new Headers(options?.headers)
    expect(headers.get('Content-Type')).toBe('application/json')
    expect(headers.get('Accept')).toBe('application/json')
    expect(headers.get('X-Test')).toBe('example')
    return Response.json({ status: 'connected' })
  }) as typeof fetch
  const result = await apiRequest('/api/v1/connections', data => data, {
    method: 'POST', json: {}, headers: { 'X-Test': 'example' }, signal: controller.signal,
  })
  expect(result).toEqual({ status: 'connected' })
  expect(calls).toBe(1)
})

test('preserves backend error code and status without raw details', async () => {
  respond(Response.json({ error: { code: 'database_unreachable', detail: 'sensitive' } }, { status: 503 }))
  const error = await apiRequest('/api/v1/connections', data => data).catch(error => error)
  expect(error).toBeInstanceOf(ApiError)
  expect(error.status).toBe(503)
  expect(error.code).toBe('database_unreachable')
  expect(JSON.stringify(error)).not.toContain('sensitive')
})

test('handles non-JSON and malformed error envelopes safely', async () => {
  for (const response of [
    new Response('<html>proxy failure</html>', { status: 502 }),
    Response.json({ error: { code: 'raw secret message' } }, { status: 500 }),
  ]) {
    respond(response)
    await expect(apiRequest('/health', data => data)).rejects.toMatchObject({ code: 'http_error' })
  }
})

test('rejects invalid JSON and responses that fail contract validation', async () => {
  respond(new Response('invalid'))
  await expect(apiRequest('/health', data => data)).rejects.toMatchObject({ code: 'invalid_response' })
  respond(Response.json({ status: 'unexpected' }))
  await expect(apiRequest('/health', () => { throw new Error('schema mismatch') }))
    .rejects.toMatchObject({ code: 'invalid_response' })
})

test('supports empty 204 responses', async () => {
  respond(new Response(null, { status: 204 }))
  expect(await apiRequest('/example', data => data)).toBeUndefined()
})

test('propagates cancellation and network failures unchanged', async () => {
  for (const error of [new DOMException('Aborted', 'AbortError'), new TypeError('Network failure')]) {
    globalThis.fetch = (async () => { throw error }) as typeof fetch
    await expect(apiRequest('/health', data => data)).rejects.toBe(error)
  }
})

test('rejects absolute and protocol-relative paths before fetching', async () => {
  globalThis.fetch = (async () => { throw new Error('must not fetch') }) as typeof fetch
  for (const path of ['https://example.com', '//example.com']) {
    await expect(apiRequest(path, data => data)).rejects.toThrow('single slash')
  }
})

test('query client caches fresh data and does not retry failed requests', async () => {
  let calls = 0
  const options = { queryKey: ['test'], queryFn: async () => ++calls }
  expect(await queryClient.fetchQuery(options)).toBe(1)
  expect(await queryClient.fetchQuery(options)).toBe(1)
  await queryClient.invalidateQueries({ queryKey: ['test'] })
  expect(await queryClient.fetchQuery(options)).toBe(2)
  let failures = 0
  await expect(queryClient.fetchQuery({
    queryKey: ['failure'],
    queryFn: async () => { failures++; throw new Error('offline') },
  })).rejects.toThrow('offline')
  expect(failures).toBe(1)
})
