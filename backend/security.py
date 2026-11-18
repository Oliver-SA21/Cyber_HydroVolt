"""JWT authentication, Argon2 password hashing and role checks."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, Request, WebSocket
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .deps import get_db
from .errors import APIError
from .models import User
from .schemas import Timestamp

ALLOWED_ROLES = {"admin", "operator", "analyst", "viewer"}

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        # Malformed hashes and other verifier failures must behave as invalid.
        return False


def create_access_token(user: User, settings: Settings) -> tuple[str, int]:
    expires_in = settings.access_token_minutes * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "roles": list(user.roles or []),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "jti": str(uuid.uuid4()),
    }
    token = jwt.encode(payload, settings.resolved_jwt_secret(), algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_access_token(token: str, settings: Settings) -> dict:
    try:
        return jwt.decode(
            token,
            settings.resolved_jwt_secret(),
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
        )
    except JWTError as exc:
        raise APIError(401, "UNAUTHENTICATED", "Token ausente, inválido o expirado.") from exc


def _token_from_request(request: Request, settings: Settings) -> str | None:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip() or None
    return request.cookies.get(settings.cookie_name)


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    settings: Settings = request.app.state.settings
    token = _token_from_request(request, settings)
    if not token:
        raise APIError(401, "UNAUTHENTICATED", "Se requiere autenticación.")
    claims = decode_access_token(token, settings)
    try:
        user_id = uuid.UUID(str(claims.get("sub")))
    except (TypeError, ValueError) as exc:
        raise APIError(401, "UNAUTHENTICATED", "Token inválido.") from exc
    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        raise APIError(401, "UNAUTHENTICATED", "Usuario inexistente o inactivo.")
    return user


def require_roles(*roles: str):
    allowed = set(roles)

    def dependency(user: User = Depends(get_current_user)) -> User:
        if not allowed.intersection(set(user.roles or [])):
            raise APIError(403, "FORBIDDEN", "El rol del usuario no permite esta operación.")
        return user

    return dependency


def authenticate_websocket(websocket: WebSocket, db: Session) -> User | None:
    """Authenticate a WebSocket using the HttpOnly cookie or a Bearer header.

    Query-string tokens are deliberately not accepted. The final transport is
    still recorded as pending decision H1 in ``websocket.md``.
    """
    settings: Settings = websocket.app.state.settings
    token = websocket.cookies.get(settings.cookie_name)
    if not token:
        header = websocket.headers.get("authorization", "")
        if header.lower().startswith("bearer "):
            token = header[7:].strip() or None
    if not token:
        return None
    try:
        claims = decode_access_token(token, settings)
        user_id = uuid.UUID(str(claims.get("sub")))
    except (APIError, TypeError, ValueError):
        return None
    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        return None
    return user


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


__all__ = [
    "ALLOWED_ROLES",
    "Timestamp",
    "authenticate_websocket",
    "create_access_token",
    "decode_access_token",
    "get_current_user",
    "hash_password",
    "require_roles",
    "utcnow",
    "verify_password",
]
