export type Classification = 'PUBLIC' | 'INTERNAL' | 'CONFIDENTIAL'

/** Du moins au plus sensible. */
export const LEVELS: Classification[] = ['PUBLIC', 'INTERNAL', 'CONFIDENTIAL']
export const LABELS: Record<Classification, string> = {
  PUBLIC: 'Public',
  INTERNAL: 'Interne',
  CONFIDENTIAL: 'Confidentiel',
}

export interface Me {
  id: string
  name: string
  department: string | null
  clearance: Classification | null
  /** Pour l'affichage seulement : c'est l'API qui refuse. */
  canWrite: boolean
}

export interface DocumentInput {
  title: string
  content: string
  classification: Classification
}

export interface Document extends DocumentInput {
  id: string
  ownerId: string
  department: string | null
  updatedAt: string
}

export class HttpError extends Error {
  constructor(readonly status: number) {
    super(MESSAGES[status] ?? `Le serveur a répondu par une erreur (${status}). Réessayez dans un instant.`)
  }
}

const MESSAGES: Record<number, string> = {
  400: 'Le document est incomplet ou trop long.',
  401: 'Votre session a expiré. Reconnectez-vous.',
  403: "Accès refusé : vos droits ne permettent pas cette action.",
  404: "Ce document n'existe pas ou ne vous est pas accessible.",
  429: 'Trop de requêtes. Patientez quelques secondes avant de réessayer.',
  409: 'Le document a été modifié entre-temps. Actualisez la liste avant de recommencer.',
}

/** Aucun jeton ici : le navigateur n'envoie que son cookie de session et le jeton anti-CSRF. */
async function call(method: string, path: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {}
  const csrf = document.cookie.match(/(?:^|; )XSRF-TOKEN=([^;]*)/)?.[1]
  if (method !== 'GET' && csrf) headers['X-XSRF-TOKEN'] = decodeURIComponent(csrf)
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const response = await fetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) throw new HttpError(response.status)
  return response
}

export const PAGE_SIZE = 20

export const me = async (): Promise<Me> => (await call('GET', '/bff/me')).json()
export const list = async (page: number): Promise<Document[]> =>
  (await call('GET', `/api/documents?page=${page}&size=${PAGE_SIZE}`)).json()
export const create = async (d: DocumentInput): Promise<Document> => (await call('POST', '/api/documents', d)).json()
export const update = async (id: string, d: DocumentInput): Promise<Document> =>
  (await call('PUT', `/api/documents/${id}`, d)).json()
export const remove = async (id: string): Promise<void> => void (await call('DELETE', `/api/documents/${id}`))
export const logout = async (): Promise<string> => (await call('POST', '/bff/logout')).text()
