from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_action
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models.models import User
from app.schemas.schemas import LoginIn, OAuthCallbackIn, RegisterIn, TokenOut, UserOut
from app.services import oauth

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    existing = db.execute(select(User).where(User.email == payload.email.lower())).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.execute(
        select(User).where(User.email == payload.email.lower())
    ).scalar_one_or_none()
    if user is None or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(user.id)
    log_action(db, user.id, "auth.login", "user", str(user.id), "Email/password login")
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


# ---- OAuth (Phase 9, extended) -------------------------------------------------

def _oauth_start(provider: str, redirect_uri: str):
    """Start an OAuth flow for a provider, returning the authorization URL."""
    try:
        url = oauth.authorize_url(provider, redirect_uri)
    except oauth.OAuthNotConfiguredError:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED,
                            detail="OAuth is not configured on this instance")
    return {"authorize_url": url}


@router.get("/oauth/github", response_model=dict)
def oauth_github_start(redirect_uri: str):
    """Start GitHub OAuth. Returns the authorization URL to redirect the user to."""
    return _oauth_start("github", redirect_uri)


@router.get("/oauth/google", response_model=dict)
def oauth_google_start(redirect_uri: str):
    """Start Google OAuth. Returns the authorization URL to redirect the user to."""
    return _oauth_start("google", redirect_uri)


def _oauth_callback(provider: str, payload: OAuthCallbackIn, db: Session):
    """Shared callback: exchange code, then find-or-create the user by provider id."""
    if not oauth.is_configured(provider):
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED,
                            detail="OAuth is not configured on this instance")
    if not oauth.state_store.verify(payload.state):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Invalid or expired OAuth state")
    try:
        profile = oauth.exchange_code(provider, payload.code, payload.redirect_uri)
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="OAuth code exchange failed")
    if not profile["email"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Could not determine a verified email from {provider}")

    id_attr = f"{provider}_id"
    provider_id = profile[id_attr]

    user = db.execute(
        select(User).where(User.email == profile["email"].lower())
    ).scalar_one_or_none()
    if user is None:
        user = User(
            email=profile["email"].lower(),
            full_name=profile["full_name"],
            **{id_attr: provider_id},
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        if not getattr(user, id_attr):
            setattr(user, id_attr, provider_id)
        if not user.full_name and profile["full_name"]:
            user.full_name = profile["full_name"]
        db.commit()

    token = create_access_token(user.id)
    log_action(db, user.id, "auth.oauth", "user", str(user.id), f"{provider} OAuth login")
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/oauth/github/callback", response_model=TokenOut)
async def oauth_github_callback(
    payload: OAuthCallbackIn,
    db: Session = Depends(get_db),
):
    """Exchange the OAuth code for a GitHub profile and issue a platform token.

    `state` must match the one issued by the authorize step (CSRF protection).
    """
    return _oauth_callback("github", payload, db)


@router.post("/oauth/google/callback", response_model=TokenOut)
async def oauth_google_callback(
    payload: OAuthCallbackIn,
    db: Session = Depends(get_db),
):
    """Exchange the OAuth code for a Google profile and issue a platform token.

    `state` must match the one issued by the authorize step (CSRF protection).
    """
    return _oauth_callback("google", payload, db)
