// Typed client for the Lumen FastAPI backend. One function per endpoint.
import type { ArticleResponse, ArticleSummary, ContextDetail, ContextResponse, ContextSummary, IdeasResponse } from './types'

/** Every backend route lives under /api (proxied by Vite in dev and nginx in Docker). */
const BASE = '/api'

/** A failed request: the HTTP status and the backend's `detail` message. */
export class ApiError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

/** The message to show for a failed call; `notFound` replaces the backend's text on a 404. */
export function errorMessage(error: unknown, notFound?: string): string {
  if (notFound && error instanceof ApiError && error.status === 404) return notFound
  return error instanceof Error ? error.message : String(error)
}

/** FastAPI puts the reason in `detail`: a string, or a list of validation errors (shown as JSON). */
function toApiError(res: Response, data: unknown): ApiError {
  const detail = (data as { detail?: unknown }).detail
  return new ApiError(res.status, typeof detail === 'string' ? detail : JSON.stringify(detail ?? res.statusText))
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init)
  const data: unknown = await res.json().catch(() => ({}))
  if (!res.ok) throw toApiError(res, data)
  return data as T
}

/** A binary download (e.g. a sample PDF) as a File, named like the server names it. */
async function requestFile(url: string, fallbackName: string): Promise<File> {
  const res = await fetch(url)
  if (!res.ok) throw toApiError(res, await res.json().catch(() => ({})))
  const name = /filename="([^"]+)"/.exec(res.headers.get('Content-Disposition') ?? '')?.[1] ?? fallbackName
  return new File([await res.blob()], name, { type: 'application/pdf' })
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

const upload = (method: string, fields: Record<string, File>): RequestInit => {
  const form = new FormData()
  for (const [name, file] of Object.entries(fields)) form.append(name, file)
  return { method, body: form }
}

export const api = {
  contexts: {
    create: (sender: File, receiver: File) =>
      request<ContextResponse>(`${BASE}/contexts`, upload('POST', { sender_pdf: sender, receiver_pdf: receiver })),
    list: () => request<ContextSummary[]>(`${BASE}/contexts`),
    get: (id: string) => request<ContextDetail>(`${BASE}/contexts/${encodeURIComponent(id)}`),
    moreIdeas: (id: string) => request<IdeasResponse>(`${BASE}/contexts/${encodeURIComponent(id)}/ideas`, json('POST', {})),
  },
  documents: {
    fileUrl: (id: string) => `${BASE}/documents/${encodeURIComponent(id)}/file`,
    thumbnailUrl: (id: string) => `${BASE}/documents/${encodeURIComponent(id)}/thumbnail`,
  },
  samples: {
    get: (role: 'sender' | 'receiver') => requestFile(`${BASE}/samples/${role}`, `${role}-sample.pdf`),
  },
  articles: {
    create: (contextId: string, prompt: string) =>
      request<ArticleResponse>(`${BASE}/articles`, json('POST', { context_id: contextId, prompt })),
    list: () => request<ArticleSummary[]>(`${BASE}/articles`),
    get: (id: string) => request<ArticleResponse>(`${BASE}/articles/${encodeURIComponent(id)}`),
    pdfUrl: (id: string) => `${BASE}/articles/${encodeURIComponent(id)}.pdf`,
  },
}
