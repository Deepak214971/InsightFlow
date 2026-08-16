export interface User {
  id: number
  email: string
  full_name: string
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Project {
  id: number
  name: string
  description: string
  created_at: string
  discussion_count: number
  intelligence_count: number
}

export interface ProjectMember {
  user_id: number
  email: string
  full_name: string
  role: 'owner' | 'admin' | 'member'
}

export interface DiscussionSummary {
  id: number
  title: string
  body: string
  source: string
  created_at: string
  author_id: number
  item_count: number
  tags: string[]
  comment_count: number
}

export interface Comment {
  id: number
  discussion_id: number
  author_id: number
  author_name: string
  body: string
  created_at: string
}

export interface IntelligenceItem {
  id: number
  discussion_id: number
  item_type: 'action' | 'decision' | 'risk' | 'dependency' | 'question'
  summary: string
  owner: string
  deadline: string
  confidence: number
  status: 'draft' | 'confirmed' | 'rejected'
  reason: string
  participants: string
  source_message: string
  provider: string
  created_at: string
}

export interface Discussion {
  id: number
  project_id: number
  author_id: number
  title: string
  body: string
  source: string
  created_at: string
  intelligence: IntelligenceItem[]
  comments: Comment[]
  tags: string[]
}

export interface Health {
  schedule: string
  dependencies: string
  risks: string
  team_activity: string
  open_actions: number
  overdue_actions: number
  high_risks: number
  unresolved_questions: number
}

export interface ActionItem {
  id: number
  summary: string
  owner: string
  deadline: string
  status: string
  discussion_title: string
  confidence: number
}

export interface DecisionItem {
  id: number
  summary: string
  reason: string
  participants: string
  source_discussion: string
  confidence: number
}

export interface Dashboard {
  health: Health
  action_center: ActionItem[]
  decision_log: DecisionItem[]
}

export interface GithubIssue {
  id: number
  number: string
  title: string
  risk_level: string
  age_days: number
  suggested_owner: string
  discussion_id: number | null
  url: string | null
  state: string
  repo: string
}

export interface SearchHit {
  kind: string
  id: number
  title: string
  snippet: string
  score: number
  project_id: number | null
  discussion_id: number | null
}

export interface KnowledgeAnswer {
  answer: string
  provider: string
  evidence: SearchHit[]
}

export interface Alert {
  id: string
  severity: string
  kind: string
  title: string
  message: string
  discussion_id: number | null
  created_at: string
}

export interface AuditLogEntry {
  id: number
  user_id: number | null
  project_id: number | null
  action: string
  resource_type: string
  resource_id: string
  detail: string
  request_id: string
  created_at: string
}

export interface SystemStatus {
  live: { status: string }
  ready: { status: string; database?: string }
  metrics: string
}
