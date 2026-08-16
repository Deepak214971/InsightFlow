from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = ""


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class OAuthCallbackIn(BaseModel):
    code: str
    state: str
    redirect_uri: str


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""


class MemberIn(BaseModel):
    email: EmailStr
    role: str = Field(default="member", pattern="^(owner|admin|member)$")


class MemberRoleIn(BaseModel):
    role: str = Field(pattern="^(owner|admin|member)$")


class MemberOut(BaseModel):
    user_id: int
    email: EmailStr
    full_name: str
    role: str


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    created_at: datetime
    discussion_count: int = 0
    intelligence_count: int = 0


class DiscussionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1)
    source: str = "web"
    tags: list[str] = []


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    discussion_id: int
    author_id: int
    author_name: str = ""
    body: str
    created_at: datetime


class TagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class IntelligenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    discussion_id: int
    item_type: str
    summary: str
    owner: str
    deadline: str
    confidence: float
    status: str
    reason: str
    participants: str
    source_message: str
    provider: str
    created_at: datetime


class DiscussionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    author_id: int
    title: str
    body: str
    source: str
    created_at: datetime
    intelligence: list[IntelligenceOut] = []
    comments: list[CommentOut] = []
    tags: list[str] = []


class IntelligenceConfirmIn(BaseModel):
    status: str = Field(pattern="^(confirmed|rejected)$")


class DashboardHealth(BaseModel):
    schedule: str
    dependencies: str
    risks: str
    team_activity: str
    open_actions: int
    overdue_actions: int
    high_risks: int
    unresolved_questions: int


class ActionItem(BaseModel):
    id: int
    summary: str
    owner: str
    deadline: str
    status: str
    discussion_title: str
    confidence: float


class DecisionItem(BaseModel):
    id: int
    summary: str
    reason: str
    participants: str
    source_discussion: str
    confidence: float


class DashboardOut(BaseModel):
    health: DashboardHealth
    action_center: list[ActionItem]
    decision_log: list[DecisionItem]


class GithubIssueOut(BaseModel):
    id: int
    number: str
    title: str
    risk_level: str
    age_days: int
    suggested_owner: str
    discussion_id: int | None = None
    url: str | None = None
    state: str = "open"
    repo: str = ""


class SearchHit(BaseModel):
    kind: str
    id: int
    title: str
    snippet: str
    score: float
    project_id: int | None = None
    discussion_id: int | None = None


class KnowledgeAnswer(BaseModel):
    answer: str
    provider: str
    evidence: list[SearchHit]


class Alert(BaseModel):
    id: str
    severity: str
    kind: str
    title: str
    message: str
    discussion_id: int | None = None
    created_at: str = ""


class AlertsOut(BaseModel):
    alerts: list[Alert]
