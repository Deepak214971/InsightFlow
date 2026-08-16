import type {
  Alert,
  AuditLogEntry,
  Comment,
  Dashboard,
  Discussion,
  DiscussionSummary,
  GithubIssue,
  IntelligenceItem,
  KnowledgeAnswer,
  Project,
  ProjectMember,
  SearchHit,
  TokenResponse,
  User,
} from '../types'

const TOKEN_KEY = 'insightflow_token'
const USER_KEY = 'insightflow_user'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function getUser(): User | null {
  const raw = localStorage.getItem(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as User
  } catch {
    return null
  }
}

export function setSession(token: string, user: User): void {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearSession(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(path, { ...options, headers })
  if (res.status === 401) {
    clearSession()
    window.location.href = '/login'
    throw new Error('Unauthorized')
  }
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const body = await res.json()
      if (body.detail) detail = body.detail
    } catch {
      /* ignore */
    }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  login: (email: string, password: string) =>
    request<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  register: (email: string, password: string, full_name: string) =>
    request<TokenResponse>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password, full_name }),
    }),
  projects: () => request<Project[]>('/api/v1/projects'),
  createProject: (name: string, description: string) =>
    request<Project>('/api/v1/projects', {
      method: 'POST',
      body: JSON.stringify({ name, description }),
    }),
  discussions: (projectId: number) =>
    request<DiscussionSummary[]>(`/api/v1/projects/${projectId}/discussions`),
  createDiscussion: (projectId: number, title: string, body: string, tags: string[]) =>
    request<Discussion>(`/api/v1/projects/${projectId}/discussions`, {
      method: 'POST',
      body: JSON.stringify({ title, body, tags }),
    }),
  discussion: (id: number) => request<Discussion>(`/api/v1/discussions/${id}`),
  analyze: (id: number) =>
    request<{ created: number; discussion_id: number; provider: string }>(
      `/api/v1/discussions/${id}/analyze`,
      { method: 'POST' },
    ),
  intelligence: (id: number) =>
    request<IntelligenceItem[]>(`/api/v1/discussions/${id}/intelligence`),
  confirm: (itemId: number, status: string) =>
    request<IntelligenceItem>(`/api/v1/intelligence/${itemId}/confirm`, {
      method: 'POST',
      body: JSON.stringify({ status }),
    }),
  addComment: (discussionId: number, body: string) =>
    request<Comment>(`/api/v1/discussions/${discussionId}/comments`, {
      method: 'POST',
      body: JSON.stringify({ body }),
    }),
  projectTags: (projectId: number) =>
    request<{ id: number; name: string }[]>(`/api/v1/projects/${projectId}/tags`),
  dashboard: (projectId: number) =>
    request<Dashboard>(`/api/v1/dashboard/projects/${projectId}`),
  githubIssues: () => request<GithubIssue[]>('/api/v1/github/issues'),
  search: (q: string) => request<SearchHit[]>(`/api/v1/search?q=${encodeURIComponent(q)}`),
  ask: (q: string) =>
    request<KnowledgeAnswer>(`/api/v1/knowledge/ask?q=${encodeURIComponent(q)}`),
  alerts: (projectId: number) =>
    request<{ alerts: Alert[] }>(`/api/v1/alerts/projects/${projectId}`),
  auditLogs: () => request<AuditLogEntry[]>('/api/v1/audit/logs'),
  projectMembers: (projectId: number) =>
    request<ProjectMember[]>(`/api/v1/projects/${projectId}/members`),
  addMember: (projectId: number, email: string, role: string) =>
    request<ProjectMember>(`/api/v1/projects/${projectId}/members`, {
      method: 'POST',
      body: JSON.stringify({ email, role }),
    }),
  changeMemberRole: (projectId: number, userId: number, role: string) =>
    request<ProjectMember>(`/api/v1/projects/${projectId}/members/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    }),
  removeMember: (projectId: number, userId: number) =>
    request<null>(`/api/v1/projects/${projectId}/members/${userId}`, { method: 'DELETE' }),
  healthLive: () => request<{ status: string }>('/health/live'),
  healthReady: () => request<{ status: string; database?: string }>('/health/ready'),
  metrics: () =>
    fetch('/metrics').then(async (res) => {
      if (!res.ok) throw new Error('Metrics unavailable')
      return res.text()
    }),
  oauthGitHubUrl: (redirectUri: string) =>
    request<{ authorize_url: string }>(
      `/api/v1/auth/oauth/github?redirect_uri=${encodeURIComponent(redirectUri)}`,
    ),
  oauthGitHubCallback: (code: string, state: string, redirectUri: string) =>
    request<TokenResponse>('/api/v1/auth/oauth/github/callback', {
      method: 'POST',
      body: JSON.stringify({ code, state, redirect_uri: redirectUri }),
    }),
  oauthGoogleUrl: (redirectUri: string) =>
    request<{ authorize_url: string }>(
      `/api/v1/auth/oauth/google?redirect_uri=${encodeURIComponent(redirectUri)}`,
    ),
  oauthGoogleCallback: (code: string, state: string, redirectUri: string) =>
    request<TokenResponse>('/api/v1/auth/oauth/google/callback', {
      method: 'POST',
      body: JSON.stringify({ code, state, redirect_uri: redirectUri }),
    }),
}
