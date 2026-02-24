import secrets
from datetime import datetime, timedelta, timezone
from typing import TypedDict

from fastapi import Header, HTTPException

from app.core.config import settings


class SessionUser(TypedDict):
    user_id: int
    role: str


_SESSION_STORE: dict[str, dict] = {}


def create_session(user_id: int, role: str) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.SESSION_TTL_HOURS)
    _SESSION_STORE[token] = {"user_id": user_id, "role": role, "expires_at": expires_at}
    return token


def get_current_session_user(authorization: str | None = Header(default=None)) -> SessionUser:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Missing or invalid authorization header")

    token = authorization.split(" ", 1)[1].strip()
    session = _SESSION_STORE.get(token)
    if not session:
        raise HTTPException(401, "Invalid session token")

    if datetime.now(timezone.utc) > session["expires_at"]:
        _SESSION_STORE.pop(token, None)
        raise HTTPException(401, "Session expired")

    return {"user_id": session["user_id"], "role": session["role"]}
