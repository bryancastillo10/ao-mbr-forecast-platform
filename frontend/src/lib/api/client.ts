export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string) {
    super(code)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

type RequestOptions = Omit<RequestInit, 'body' | 'credentials'> & {
  json?: unknown
}

// Use the backend origin, without /api/v1: /health is not versioned.
const backendUrl = (import.meta.env?.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000')
  .replace(/\/+$/, '')

export async function apiRequest<T>(
  path: string,
  decode: (data: unknown) => T,
  { json, headers, ...options }: RequestOptions = {},
): Promise<T> {
  if (!path.startsWith('/') || path.startsWith('//')) {
    throw new Error('API paths must start with a single slash')
  }

  const requestHeaders = new Headers(headers)
  requestHeaders.set('Accept', 'application/json')
  if (json !== undefined) requestHeaders.set('Content-Type', 'application/json')

  // Fetch errors (including AbortError) propagate without exposing request data.
  const response = await fetch(`${backendUrl}${path}`, {
    ...options,
    headers: requestHeaders,
    credentials: 'omit',
    body: json === undefined ? undefined : JSON.stringify(json),
  })

  if (!response.ok) {
    let code = 'http_error'
    try {
      const data: unknown = await response.json()
      if (
        typeof data === 'object' && data !== null && 'error' in data &&
        typeof data.error === 'object' && data.error !== null &&
        'code' in data.error && typeof data.error.code === 'string' &&
        /^[a-z][a-z0-9_]{0,99}$/.test(data.error.code)
      ) {
        code = data.error.code
      }
    } catch (error) {
      if (options.signal?.aborted) throw error
      // Proxies may return HTML or an empty body. Do not retain that body.
    }
    throw new ApiError(response.status, code)
  }

  let data: unknown
  try {
    data = response.status === 204 ? undefined : await response.json()
  } catch (error) {
    if (options.signal?.aborted) throw error
    throw new ApiError(response.status, 'invalid_response')
  }
  try {
    return decode(data)
  } catch {
    throw new ApiError(response.status, 'invalid_response')
  }
}
