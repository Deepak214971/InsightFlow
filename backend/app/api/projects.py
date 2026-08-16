from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_project_for_user, require_role
from app.core.audit import log_action
from app.database import get_db
from app.models.models import (
    Comment,
    Discussion,
    IntelligenceItem,
    Project,
    ProjectMember,
    Role,
    Tag,
    User,
    discussion_tags,
)
from app.schemas.schemas import MemberIn, MemberOut, MemberRoleIn, ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectOut])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(Project, func.count(Discussion.id))
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .outerjoin(Discussion, Discussion.project_id == Project.id)
        .where(ProjectMember.user_id == user.id)
        .group_by(Project.id)
        .order_by(Project.created_at.desc())
    )
    result = []
    for project, discussion_count in db.execute(stmt).all():
        result.append(
            ProjectOut(
                **{
                    "id": project.id,
                    "name": project.name,
                    "description": project.description,
                    "created_at": project.created_at,
                    "discussion_count": discussion_count,
                    "intelligence_count": _intelligence_count(db, project.id),
                }
            )
        )
    return result


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = Project(name=payload.name.strip(), description=payload.description.strip())
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id, role=Role.OWNER))
    db.commit()
    db.refresh(project)
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        discussion_count=0,
        intelligence_count=0,
    )


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    project: Project = Depends(get_project_for_user),
    db: Session = Depends(get_db),
):
    count = db.execute(
        select(func.count(Discussion.id)).where(Discussion.project_id == project_id)
    ).scalar_one()
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        discussion_count=count,
        intelligence_count=_intelligence_count(db, project_id),
    )


@router.get("/{project_id}/discussions", response_model=list[dict])
def list_discussions(
    project_id: int,
    project: Project = Depends(get_project_for_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Discussion).where(Discussion.project_id == project_id)
        .order_by(Discussion.created_at.desc())
    ).scalars().all()
    out = []
    for d in rows:
        tags = db.execute(
            select(Tag.name)
            .join(discussion_tags, discussion_tags.c.tag_id == Tag.id)
            .where(discussion_tags.c.discussion_id == d.id)
        ).scalars().all()
        out.append({
            "id": d.id,
            "title": d.title,
            "body": d.body,
            "source": d.source,
            "created_at": d.created_at,
            "author_id": d.author_id,
            "item_count": _item_count(db, d.id),
            "tags": list(tags),
            "comment_count": db.execute(
                select(func.count(Comment.id)).where(Comment.discussion_id == d.id)
            ).scalar_one(),
        })
    return out


def _intelligence_count(db: Session, project_id: int) -> int:
    return db.execute(
        select(func.count(IntelligenceItem.id))
        .join(Discussion, Discussion.id == IntelligenceItem.discussion_id)
        .where(Discussion.project_id == project_id)
    ).scalar_one()


def _item_count(db: Session, discussion_id: int) -> int:
    return db.execute(
        select(func.count(IntelligenceItem.id)).where(
            IntelligenceItem.discussion_id == discussion_id
        )
    ).scalar_one()


# ---- Members (RBAC, Phase 9) -----------------------------------------------

@router.get("/{project_id}/members", response_model=list[MemberOut])
def list_members(
    project_id: int,
    project: Project = Depends(get_project_for_user),
    db: Session = Depends(get_db),
):
    """List project members. Any member can view."""
    members = db.execute(
        select(ProjectMember, User)
        .join(User, User.id == ProjectMember.user_id)
        .where(ProjectMember.project_id == project_id)
    ).all()
    return [
        MemberOut(
            user_id=m.user_id,
            email=m_user.email,
            full_name=m_user.full_name,
            role=m.role.value,
        )
        for m, m_user in members
    ]


@router.post("/{project_id}/members", response_model=MemberOut,
             status_code=status.HTTP_201_CREATED)
def add_member(
    project_id: int,
    payload: MemberIn,
    project: Project = Depends(get_project_for_user),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add a member by email. Requires owner or admin role."""
    require_role(project, user, db, Role.OWNER, Role.ADMIN)
    member_user = db.execute(
        select(User).where(User.email == payload.email.lower())
    ).scalar_one_or_none()
    if member_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    existing = db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == member_user.id,
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already a member")
    role = Role(payload.role)
    db.add(ProjectMember(project_id=project_id, user_id=member_user.id, role=role))
    db.commit()
    log_action(db, user.id, "project.member_add", "project", str(project_id),
               f"Added {member_user.email} as {role.value}", project_id=project_id)
    return MemberOut(
        user_id=member_user.id,
        email=member_user.email,
        full_name=member_user.full_name,
        role=role.value,
    )


@router.patch("/{project_id}/members/{member_user_id}", response_model=MemberOut)
def change_member_role(
    project_id: int,
    member_user_id: int,
    payload: MemberRoleIn,
    project: Project = Depends(get_project_for_user),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change a member's role. Requires owner or admin role."""
    require_role(project, user, db, Role.OWNER, Role.ADMIN)
    membership = db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == member_user_id,
        )
    ).scalar_one_or_none()
    if membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    new_role = Role(payload.role)
    if membership.role == Role.OWNER and new_role != Role.OWNER:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Cannot demote the project owner")
    membership.role = new_role
    db.commit()
    member_user = db.get(User, member_user_id)
    log_action(db, user.id, "project.member_role", "project", str(project_id),
               f"Changed role of user {member_user_id} to {new_role.value}",
               project_id=project_id)
    return MemberOut(
        user_id=member_user_id,
        email=member_user.email if member_user else "",
        full_name=member_user.full_name if member_user else "",
        role=new_role.value,
    )


@router.delete("/{project_id}/members/{member_user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    project_id: int,
    member_user_id: int,
    project: Project = Depends(get_project_for_user),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove a member. Requires owner or admin role."""
    require_role(project, user, db, Role.OWNER, Role.ADMIN)
    membership = db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == member_user_id,
        )
    ).scalar_one_or_none()
    if membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    if membership.role == Role.OWNER:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Cannot remove the project owner")
    db.delete(membership)
    db.commit()
    log_action(db, user.id, "project.member_remove", "project", str(project_id),
               f"Removed user {member_user_id}", project_id=project_id)
    return None
