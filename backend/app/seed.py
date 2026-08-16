"""Seed a demo user, project, discussion, and intelligence so the preview is
instantly explorable."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.models import (
    Comment,
    Discussion,
    IntelligenceItem,
    IntelligenceStatus,
    IntelligenceType,
    Project,
    ProjectMember,
    Role,
    Tag,
    User,
)

logger = logging.getLogger(__name__)

DEMO_USER = "demo@intelligence.app"
DEMO_PASSWORD = "demo1234"

DEMO_DISCUSSIONS = [
    {
        "title": "Certification & firmware timeline",
        "body": (
            "We can't complete certification until the new firmware arrives. "
            "Rahul will coordinate with Samsung and get it by Friday. "
            "Amit is automating the test harness to be ready by Aug 16. "
            "If firmware slips past Friday, the Aug 20 release is at risk. "
            "Priya asked: who should own the release notes?"
        ),
    },
    {
        "title": "Release decision - Aug 20",
        "body": (
            "We decided to move the release to Aug 20. "
            "Reason: certification requires additional testing. "
            "Participants: Rahul, Amit, Priya. "
            "The release depends on the retry-logic PR (#421) being merged. "
            "Question: does anyone know if the API timeout affects staging?"
        ),
    },
]


def seed_demo_data() -> None:
    db = SessionLocal()
    try:
        user = db.execute(select(User).where(User.email == DEMO_USER)).scalar_one_or_none()
        if user is None:
            _seed_fresh(db)
            db.commit()
            logger.info("Seeded demo data: user=%s", DEMO_USER)
            return

        _enrich_existing(db, user)
        db.commit()
    finally:
        db.close()


def _seed_fresh(db: Session) -> None:
    user = User(
        email=DEMO_USER,
        full_name="Demo Product Manager",
        password_hash=hash_password(DEMO_PASSWORD),
    )
    db.add(user)
    db.flush()

    project = Project(
        name="Certification Sprint",
        description="Demo project showcasing the intelligence platform.",
    )
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id, role=Role.OWNER))

    discussions_created: list[Discussion] = []
    for spec in DEMO_DISCUSSIONS:
        discussion = Discussion(
            project_id=project.id,
            author_id=user.id,
            title=spec["title"],
            body=spec["body"],
            source="seed",
        )
        db.add(discussion)
        db.flush()
        _seed_intelligence(db, discussion, spec["body"])
        if "release" in spec["title"].lower():
            db.add(Comment(
                discussion_id=discussion.id,
                author_id=user.id,
                body="Agreed during the sync - confirming the Aug 20 target.",
            ))
        discussions_created.append(discussion)

    db.flush()
    certification_tag = Tag(project_id=project.id, name="certification")
    release_tag = Tag(project_id=project.id, name="release")
    db.add_all([certification_tag, release_tag])
    db.flush()
    certification_tag.discussions.append(discussions_created[0])
    release_tag.discussions.append(discussions_created[1])


def _enrich_existing(db: Session, user: User) -> None:
    """Idempotently add seed enrichments (tags/comments) if missing."""
    project = db.execute(
        select(Project).join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user.id)
    ).scalars().first()
    if project is None:
        return

    existing_tags = {t.name for t in db.execute(
        select(Tag).where(Tag.project_id == project.id)
    ).scalars()}
    discussions = db.execute(
        select(Discussion).where(Discussion.project_id == project.id).order_by(Discussion.id.asc())
    ).scalars().all()
    if not discussions:
        return

    comment_exists = db.execute(
        select(Comment).where(Comment.discussion_id == discussions[-1].id)
    ).scalar_one_or_none()
    if "certification" not in existing_tags or "release" not in existing_tags:
        tag_map = {}
        for name in ("certification", "release"):
            if name not in existing_tags:
                tag = Tag(project_id=project.id, name=name)
                db.add(tag)
                db.flush()
                tag_map[name] = tag
        cert = tag_map.get("certification") or next(
            (t for t in db.execute(select(Tag).where(Tag.project_id == project.id)).scalars()
             if t.name == "certification"), None
        )
        rel = tag_map.get("release") or next(
            (t for t in db.execute(select(Tag).where(Tag.project_id == project.id)).scalars()
             if t.name == "release"), None
        )
        if cert and discussions[0] not in cert.discussions:
            cert.discussions.append(discussions[0])
        if rel and len(discussions) > 1 and discussions[1] not in rel.discussions:
            rel.discussions.append(discussions[1])

    if comment_exists is None and len(discussions) > 1:
        db.add(Comment(
            discussion_id=discussions[-1].id,
            author_id=user.id,
            body="Agreed during the sync - confirming the Aug 20 target.",
        ))


def _seed_intelligence(db: Session, discussion: Discussion, body: str) -> None:
    if "firmware" in body and "certification" in body:
        db.add(
            IntelligenceItem(
                discussion_id=discussion.id,
                item_type=IntelligenceType.RISK,
                summary="Firmware dependency may delay certification",
                confidence=0.92,
                status=IntelligenceStatus.CONFIRMED,
                source_message="We can't complete certification until the new firmware arrives.",
                provider="seed",
            )
        )
        db.add(
            IntelligenceItem(
                discussion_id=discussion.id,
                item_type=IntelligenceType.ACTION,
                summary="Coordinate with Samsung for firmware delivery",
                owner="Rahul",
                deadline="Friday",
                confidence=0.9,
                status=IntelligenceStatus.CONFIRMED,
                source_message="Rahul will coordinate with Samsung and get it by Friday.",
                provider="seed",
            )
        )
        db.add(
            IntelligenceItem(
                discussion_id=discussion.id,
                item_type=IntelligenceType.DEPENDENCY,
                summary="Firmware availability",
                confidence=0.85,
                status=IntelligenceStatus.CONFIRMED,
                source_message="We can't complete certification until the new firmware arrives.",
                provider="seed",
            )
        )
        db.add(
            IntelligenceItem(
                discussion_id=discussion.id,
                item_type=IntelligenceType.ACTION,
                summary="Automate test harness",
                owner="Amit",
                deadline="Aug 16",
                confidence=0.8,
                status=IntelligenceStatus.CONFIRMED,
                source_message="Amit is automating the test harness to be ready by Aug 16.",
                provider="seed",
            )
        )
    if "release" in body and "decision" not in body and "Risk" in body:
        pass
    if "Aug 20" in body and "decided" in body:
        db.add(
            IntelligenceItem(
                discussion_id=discussion.id,
                item_type=IntelligenceType.DECISION,
                summary="Move release to Aug 20",
                reason="Certification requires additional testing",
                participants="Rahul, Amit, Priya",
                confidence=0.95,
                status=IntelligenceStatus.CONFIRMED,
                source_message="We decided to move the release to Aug 20.",
                provider="seed",
            )
        )
        db.add(
            IntelligenceItem(
                discussion_id=discussion.id,
                item_type=IntelligenceType.DEPENDENCY,
                summary="Retry-logic PR #421 merge",
                confidence=0.8,
                status=IntelligenceStatus.CONFIRMED,
                source_message="The release depends on the retry-logic PR (#421) being merged.",
                provider="seed",
            )
        )
