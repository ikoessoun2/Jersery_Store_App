/** Browser client for Django's HttpOnly session and CSRF cookies. */

export type PageResult<T> = { count: number; next: string | null; previous: string | null; results: T[] }
type RequestOptions = Omit<RequestInit, 'body'> & { body?: unknown }

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

const feedbackLabels: Record<string, string> = {
  sku: 'Stock code', first_name: 'First name', last_name: 'Last name',
  phone_number: 'Phone number', idempotency_key: 'Adjustment',
}

function describeError(value: unknown): string {
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.map(describeError).filter(Boolean).join(' ')
  if (value && typeof value === 'object') {
    return Object.entries(value).filter(([key]) => key !== 'code').map(([key, detail]) => {
      const message = describeError(detail)
      return message && key !== 'detail' && key !== 'non_field_errors'
        ? `${feedbackLabels[key] ?? key.replaceAll('_', ' ')}: ${message}`
        : message
    }).filter(Boolean).join(' ')
  }
  return ''
}

let csrfToken: Promise<string> | undefined
let refreshRequest: Promise<boolean> | undefined
export const SESSION_EXPIRED = 'store:session-expired'

function getCsrfToken() {
  // Read the masked token from Django. The CSRF cookie itself stays HttpOnly.
  csrfToken ??= fetch('/api/csrf/', { credentials: 'include', cache: 'no-store' })
    .then(async (response) => {
      if (!response.ok) throw new Error('CSRF bootstrap failed')
      const { csrf_token } = await response.json() as { csrf_token: string }
      if (!csrf_token) throw new Error('CSRF token missing')
      return csrf_token
    })
    .catch(() => {
      csrfToken = undefined
      throw new ApiError(0, 'Could not prepare a secure request. Try again.')
    })
  return csrfToken
}

async function send(path: string, options: RequestOptions, retryCsrf = true): Promise<Response> {
  const { body, ...request } = options
  const headers = new Headers(request.headers)
  headers.set('Accept', 'application/json')
  const multipart = body instanceof FormData
  // The browser supplies the multipart boundary. JSON requests keep the existing encoding.
  if (body !== undefined && !multipart) headers.set('Content-Type', 'application/json')
  const unsafe = !['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes((request.method ?? 'GET').toUpperCase())
  if (unsafe) headers.set('X-CSRFToken', await getCsrfToken())

  let response: Response
  try {
    response = await fetch(path, {
      ...request, headers, credentials: 'include',
      body: multipart ? body : body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'Could not reach the server. Check your connection and try again.')
  }
  if (unsafe && retryCsrf && response.status === 403) {
    const error = await response.clone().json().catch(() => null)
    if (error?.code === 'csrf_failed') {
      // Django rejected this request before dispatch. Only this 403 is safe to retry.
      csrfToken = undefined
      return send(path, options, false)
    }
  }
  if (response.ok && path === '/login/') csrfToken = undefined
  return response
}

function refreshSession() {
  // Share one rotation across concurrent requests so they do not reuse a refresh token.
  refreshRequest ??= send('/token/refresh/', { method: 'POST' })
    .then((response) => {
      // A 401 means Django rejected the session and expired both JWT cookies.
      if (response.status === 401) window.dispatchEvent(new Event(SESSION_EXPIRED))
      return response.ok
    }, () => false)
    .finally(() => { refreshRequest = undefined })
  return refreshRequest
}

/** Send a JSON API request, recover an expired access cookie once, and explain failures. */
export async function api<T>(path: string, options: RequestOptions = {}, mayRefresh = true): Promise<T> {
  const response = await send(path, options)
  if (response.status === 401 && mayRefresh && await refreshSession()) return api<T>(path, options, false)
  if (response.status === 204) return undefined as T
  const data = response.headers.get('Content-Type')?.includes('json')
    ? await response.json().catch(() => null)
    : null
  if (!response.ok) {
    const fallback = response.status >= 500
      ? 'The server could not complete the request. Try again.'
      : `The request was rejected (HTTP ${response.status}).`
    throw new ApiError(response.status, describeError(data) || fallback)
  }
  return data as T
}

/** Keep pagination and filtering on the server. */
export function listPage<T>(path: string, page: number, search = '', pageSize = 20, filters: Record<string, string> = {}) {
  const query = new URLSearchParams({ page: String(page), page_size: String(pageSize) })
  if (search.trim()) query.set('search', search.trim())
  for (const [name, value] of Object.entries(filters)) if (value) query.set(name, value)
  return api<PageResult<T>>(`${path}?${query}`)
}
