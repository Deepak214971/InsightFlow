"""OAuth 2.0 authorization-code flows for GitHub and Google.

Enables "Sign in with GitHub" and "Sign in with Google". When no OAuth
credentials are configured for a provider the feature is disabled and login
falls back to email/password.
"""

from __future__ import annotations

import logging
import secrets
import time
import urllib.parse
from collections import OrderedDict

from app.config import settings

logger = logging.getLogger(__name__)

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"
GITHUB_USER_EMAILS_URL = "https://api.github.com/user/emails"

GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USER_URL = "https://www.googleapis.com/oauth2/v2/userinfo"

PROVIDERS = ("github", "google")


class OAuthNotConfiguredError(RuntimeError):
    """Raised when OAuth is requested but credentials are missing."""


class OAuthStateStore:
    """Short-lived in-memory OAuth state store to prevent CSRF on the callback."""

    def __init__(self, ttl_seconds: int = 600, max_entries: int = 1000):
        self._ttl = ttl_seconds
        self._max = max_entries
        self._store: OrderedDict[str, float] = OrderedDict()

    def create(self) -> str:
        state = secrets.token_urlsafe(32)
        self._store[state] = time.monotonic() + self._ttl
        self._store.move_to_end(state)
        while len(self._store) > self._max:
            self._store.popitem(last=False)
        return state

    def verify(self, state: str) -> bool:
        expires_at = self._store.get(state)
        if expires_at is None:
            return False
        if time.monotonic() > expires_at:
            self._store.pop(state, None)
            return False
        self._store.pop(state, None)
        return True


state_store = OAuthStateStore()


def is_configured(provider: str = "github") -> bool:
    if provider == "google":
        return bool(settings.oauth_google_client_id and settings.oauth_google_client_secret)
    return bool(settings.oauth_github_client_id and settings.oauth_github_client_secret)


def _credentials(provider: str) -> tuple[str, str]:
    if provider == "google":
        return settings.oauth_google_client_id, settings.oauth_google_client_secret
    return settings.oauth_github_client_id, settings.oauth_github_client_secret


def authorize_url(provider: str, redirect_uri: str) -> str:
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown OAuth provider: {provider}")
    if not is_configured(provider):
        raise OAuthNotConfiguredError("OAuth is not configured")
    client_id, _ = _credentials(provider)
    state = state_store.create()
    if provider == "google":
        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "online",
        }
        return f"{GOOGLE_AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": "read:user user:email",
        "state": state,
    }
    return f"{GITHUB_AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"


async def exchange_code(provider: str, code: str, redirect_uri: str) -> dict:
    """Exchange the authorization code for a provider profile."""
    import httpx

    client_id, client_secret = _credentials(provider)
    if provider == "google":
        token_resp = await httpx.AsyncClient(timeout=15).post(
            GOOGLE_TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        token_resp.raise_for_status()
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise RuntimeError("OAuth token exchange failed")

        headers = {"Authorization": f"Bearer {access_token}"}
        async with httpx.AsyncClient(timeout=15) as client:
            user_resp = await client.get(GOOGLE_USER_URL, headers=headers)
            user_resp.raise_for_status()
            profile = user_resp.json()

        return {
            "google_id": str(profile.get("id", "")),
            "email": profile.get("email") or "",
            "full_name": profile.get("name") or profile.get("given_name") or "",
        }

    token_resp = await httpx.AsyncClient(timeout=15).post(
        GITHUB_TOKEN_URL,
        headers={"Accept": "application/json"},
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "redirect_uri": redirect_uri,
        },
    )
    token_resp.raise_for_status()
    token_data = token_resp.json()
    access_token = token_data.get("access_token")
    if not access_token:
        raise RuntimeError("OAuth token exchange failed")

    headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"}
    async with httpx.AsyncClient(timeout=15) as client:
        user_resp = await client.get(GITHUB_USER_URL, headers=headers)
        user_resp.raise_for_status()
        profile = user_resp.json()

        emails_resp = await client.get(GITHUB_USER_EMAILS_URL, headers=headers)
        email = profile.get("email")
        if not email and emails_resp.status_code == 200:
            emails = emails_resp.json()
            email = next(
                (e.get("email") for e in emails if e.get("primary") and e.get("verified")),
                emails[0].get("email") if emails else None,
            )

    return {
        "github_id": str(profile.get("id", "")),
        "email": email or "",
        "full_name": profile.get("name") or profile.get("login") or "",
    }
