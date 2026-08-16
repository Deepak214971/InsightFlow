from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user, get_project_for_user
from app.core.audit import log_action
from app.core.reliability import idempotency_store
from app.database import get_db
from app.models.models import (
    Comment,
    Discussion,
    IntelligenceItem,
    IntelligenceStatus,
    Project,
    Tag,
    User,
)
from app.schemas.schemas import (
    CommentIn,
    CommentOut,
    DiscussionCreate,
    DiscussionOut,
    IntelligenceConfirmIn,
    IntelligenceOut,
    TagOut,
)
from app.services.analysis import analyze_discussion

router = APIRouter(tags=["discussions"])


@router.post("/projects/{project_id}/discussions", response_model=DiscussionOut,
             status_code=status.HTTP_201_CREATED)
def create_discussion(
    project_id: int,
    payload: DiscussionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_project_for_user(project_id, user, db)
    discussion = Discussion(
        project_id=project_id,
        author_id=user.id,
        title=payload.title.strip(),
        body=payload.body.strip(),
        source=payload.source,
    )
    if payload.tags:
        discussion.tags = _resolve_tags(db, project_id, payload.tags)
    db.add(discussion)
    db.commit()
    db.refresh(discussion)
    log_action(db, user.id, "discussion.create", "discussion", str(discussion.id),
               f"Created discussion in project {project_id}", project_id=project_id)
    return _serialize_discussion(db, discussion)


@router.get("/discussions/{discussion_id}", response_model=DiscussionOut)
def get_discussion(
    discussion_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    discussion = _get_authorized_discussion(db, user, discussion_id)
    return _serialize_discussion(db, discussion)


@router.post("/discussions/{discussion_id}/analyze", response_model=dict)
def analyze(
    discussion_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    discussion = _get_authorized_discussion(db, user, discussion_id)
    if idempotency_key:
        cached = idempotency_store.get(idempotency_key, f"analyze:{discussion_id}")
        if cached is not None:
            return cached
    created = analyze_discussion(db, discussion_id, discussion.body)
    log_action(db, user.id, "discussion.analyze", "discussion", str(discussion_id),
               f"AI extraction created {created} items",
               project_id=discussion.project_id)
    result = {"created": created, "discussion_id": discussion_id, "provider": "active"}
    if idempotency_key:
        idempotency_store.put(idempotency_key, f"analyze:{discussion_id}", result)
    return result


@router.get("/discussions/{discussion_id}/intelligence", response_model=list[IntelligenceOut])
def list_intelligence(
    discussion_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    discussion = _get_authorized_discussion(db, user, discussion_id)
    items = (
        db.query(IntelligenceItem)
        .filter(IntelligenceItem.discussion_id == discussion_id)
        .order_by(IntelligenceItem.created_at.desc())
        .all()
    )
    return [IntelligenceOut.model_validate(i) for i in items]


@router.post("/intelligence/{item_id}/confirm", response_model=IntelligenceOut)
def confirm_intelligence(
    item_id: int,
    payload: IntelligenceConfirmIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.get(IntelligenceItem, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    _get_authorized_discussion(db, user, item.discussion_id)
    item.status = IntelligenceStatus(payload.status)
    db.commit()
    db.refresh(item)
    log_action(db, user.id, "intelligence.confirm", "intelligence", str(item_id),
               f"Set status to {payload.status}")
    return IntelligenceOut.model_validate(item)


# ---- Comments -------------------------------------------------------------

@router.get("/discussions/{discussion_id}/comments", response_model=list[CommentOut])
def list_comments(
    discussion_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    discussion = _get_authorized_discussion(db, user, discussion_id)
    comments = (
        db.execute(
            select(Comment).where(Comment.discussion_id == discussion_id)
            .order_by(Comment.created_at.asc())
        )
        .scalars()
        .all()
    )
    return [_serialize_comment(c) for c in comments]


@router.post("/discussions/{discussion_id}/comments", response_model=CommentOut,
             status_code=status.HTTP_201_CREATED)
def add_comment(
    discussion_id: int,
    payload: CommentIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    discussion = _get_authorized_discussion(db, user, discussion_id)
    comment = Comment(discussion_id=discussion_id, author_id=user.id, body=payload.body.strip())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    log_action(db, user.id, "discussion.comment", "discussion", str(discussion_id),
               project_id=discussion.project_id)
    return _serialize_comment(comment)


# ---- Tags -------------------------------------------------------------

@router.get("/projects/{project_id}/tags", response_model=list[TagOut])
def list_tags(
    project_id: int,
    project: Project = Depends(get_project_for_user),
    db: Session = Depends(get_db),
):
    tags = db.execute(
        select(Tag).where(Tag.project_id == project_id).order_by(Tag.name.asc())
    ).scalars().all()
    return [TagOut.model_validate(t) for t in tags]


# ---- Helpers -------------------------------------------------------------

def _get_authorized_discussion(db: Session, user: User, discussion_id: int) -> Discussion:
    """Fetch a discussion and enforce tenant isolation via project membership."""
    discussion = db.get(Discussion, discussion_id)
    if discussion is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Discussion not found")
    get_project_for_user(discussion.project_id, user, db)
    return discussion


def _resolve_tags(db: Session, project_id: int, names: list[str]) -> list[Tag]:
    resolved: list[Tag] = []
    seen = set()
    for name in names:
        clean = name.strip().lower()
        if not clean or clean in seen:
            continue
        seen.add(clean)
        tag = db.execute(
            select(Tag).where(Tag.project_id == project_id, Tag.name == clean)
        ).scalar_one_or_none()
        if tag is None:
            tag = Tag(project_id=project_id, name=clean)
            db.add(tag)
        resolved.append(tag)
    return resolved


def _serialize_discussion(db: Session, discussion: Discussion) -> DiscussionOut:
    db.refresh(discussion)
    loaded = db.execute(
        select(Discussion)
        .options(
            selectinload(Discussion.intelligence),
            selectinload(Discussion.comments).selectinload(Comment.author),
            selectinload(Discussion.tags),
        )
        .where(Discussion.id == discussion.id)
    ).scalar_one()
    return DiscussionOut(
        id=loaded.id,
        project_id=loaded.project_id,
        author_id=loaded.author_id,
        title=loaded.title,
        body=loaded.body,
        source=loaded.source,
        created_at=loaded.created_at,
        intelligence=[IntelligenceOut.model_validate(i) for i in loaded.intelligence],
        comments=[
            CommentOut(
                id=c.id,
                discussion_id=c.discussion_id,
                author_id=c.author_id,
                author_name=c.author.full_name or c.author.email,
                body=c.body,
                created_at=c.created_at,
            )
            for c in loaded.comments
        ],
        tags=[t.name for t in loaded.tags],
    )


def _serialize_comment(comment: Comment) -> CommentOut:
    return CommentOut(
        id=comment.id,
        discussion_id=comment.discussion_id,
        author_id=comment.author_id,
        author_name=(comment.author.full_name or comment.author.email) if comment.author else "",
        body=comment.body,
        created_at=comment.created_at,
    )
