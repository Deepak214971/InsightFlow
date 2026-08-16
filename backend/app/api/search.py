from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_project_for_user, get_user_project_ids
from app.database import get_db
from app.models.models import Discussion, IntelligenceItem, IntelligenceStatus, Project, Tag, User
from app.schemas.schemas import KnowledgeAnswer, SearchHit

router = APIRouter(tags=["search"])

STOPWORDS = {"the", "a", "an", "and", "or", "of", "to", "was", "were", "we", "is", "be",
             "why", "what", "when", "how", "did", "does", "it", "this", "that", "for"}


def _normalize(query: str) -> str:
    return "".join(ch.lower() for ch in query if ch.isalnum() or ch.isspace())


def _terms(query: str) -> list[str]:
    words = [w for w in _normalize(query).split() if w and w not in STOPWORDS]
    return words[:8]


def _user_project_ids_set(db: Session, user_id: int) -> set[int]:
    return set(get_user_project_ids(db, user_id))


@router.get("/search", response_model=list[SearchHit])
def search(
    q: str = Query(min_length=2),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Full-text search over discussions and intelligence items (Phase 5).

    Tenant isolation (Phase 9): results are scoped to the caller's projects.
    """
    project_ids = _user_project_ids_set(db, user.id)
    terms = _terms(q)
    if not terms or not project_ids:
        return []
    hits: dict[int, SearchHit] = {}

    discussions = db.execute(
        select(Discussion).where(Discussion.project_id.in_(project_ids))
        .order_by(Discussion.created_at.desc())
    ).scalars().all()
    for d in discussions:
        score = _score_text(f"{d.title}\n{d.body}", terms)
        if score > 0:
            hits[d.id] = SearchHit(
                kind="discussion",
                id=d.id,
                title=d.title,
                snippet=_snippet(d.body, terms),
                score=score,
                project_id=d.project_id,
                discussion_id=d.id,
            )

    items = db.execute(
        select(IntelligenceItem)
        .join(Discussion, Discussion.id == IntelligenceItem.discussion_id)
        .where(
            IntelligenceItem.status != IntelligenceStatus.REJECTED,
            Discussion.project_id.in_(project_ids),
        )
    ).scalars().all()
    for i in items:
        score = _score_text(f"{i.summary}\n{i.owner} {i.deadline}", terms)
        if score > 0:
            hits[f"i{i.id}"] = SearchHit(
                kind="intelligence",
                id=i.id,
                title=i.summary,
                snippet=_snippet(i.summary, terms),
                score=score,
                discussion_id=i.discussion_id,
            )

    ranked = sorted(hits.values(), key=lambda h: h.score, reverse=True)[:20]
    return ranked


@router.get("/knowledge/ask", response_model=KnowledgeAnswer)
def ask(
    q: str = Query(min_length=2),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Synthesize an answer from retrieved evidence (retriever + synthesis).

    Tenant isolation (Phase 9): evidence is scoped to the caller's projects.
    """
    project_ids = _user_project_ids_set(db, user.id)
    terms = _terms(q)
    evidence: list[SearchHit] = []
    if terms and project_ids:
        discussions = db.execute(
            select(Discussion).where(Discussion.project_id.in_(project_ids))
            .order_by(Discussion.created_at.desc())
        ).scalars().all()
        for d in discussions:
            score = _score_text(f"{d.title}\n{d.body}", terms)
            if score > 0:
                evidence.append(SearchHit(
                    kind="discussion",
                    id=d.id,
                    title=d.title,
                    snippet=_snippet(d.body, terms),
                    score=score,
                    project_id=d.project_id,
                    discussion_id=d.id,
                ))
        items = db.execute(
            select(IntelligenceItem)
            .join(Discussion, Discussion.id == IntelligenceItem.discussion_id)
            .where(
                IntelligenceItem.status != IntelligenceStatus.REJECTED,
                Discussion.project_id.in_(project_ids),
            )
        ).scalars().all()
        for i in items:
            score = _score_text(f"{i.summary}\n{i.owner} {i.deadline}", terms)
            if score > 0:
                evidence.append(SearchHit(
                    kind="intelligence",
                    id=i.id,
                    title=i.summary,
                    snippet=_snippet(i.summary, terms),
                    score=score,
                    discussion_id=i.discussion_id,
                ))
        evidence.sort(key=lambda h: h.score, reverse=True)

    if not evidence:
        return KnowledgeAnswer(
            answer="No relevant evidence found in the knowledge base yet.",
            provider="rule",
            evidence=[],
        )

    answer = _synthesize(q, evidence)
    return KnowledgeAnswer(answer=answer, provider="rule", evidence=evidence[:8])


def _score_text(text: str, terms: list[str]) -> float:
    lowered = text.lower()
    score = 0.0
    for term in terms:
        if term in lowered:
            score += 1.0
            if term in _normalize(lowered):
                score += 0.5
    return score


def _snippet(text: str, terms: list[str], radius: int = 60) -> str:
    lowered = text.lower()
    best_pos = -1
    for term in terms:
        pos = lowered.find(term)
        if pos >= 0 and (best_pos == -1 or pos < best_pos):
            best_pos = pos
    if best_pos == -1:
        return text[:160]
    start = max(0, best_pos - radius)
    end = min(len(text), best_pos + radius + 60)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    return f"{prefix}{text[start:end].strip()}{suffix}"


def _synthesize(question: str, evidence: list[SearchHit]) -> str:
    """Deterministic evidence-based synthesis. LLM providers can replace this."""
    snippets = [f"- {e.snippet}" for e in evidence[:5]]
    body = "\n".join(snippets)
    return (
        f"Based on the knowledge base, here is what the records show about "
        f"\"{question}\":\n\n{body}\n\n"
        f"Source evidence is referenced above; each item links back to its "
        f"original discussion or intelligence record."
    )
