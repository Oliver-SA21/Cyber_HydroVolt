"""JWT authentication, Argon2 password hashing and role checks.

Approved user roles are exactly ``admin``, ``admin_tic`` and ``operator``.
``admin_tic`` is recognised as a valid role, but its detailed permission matrix
is still pending approval; until then it only receives the same read access as
any authenticated user. It is never silently promoted to ``admin``.

Bots are separate technical principals (``TechnicalEmitter``). They use a
dedicated ``X-Emitter-Token`` header, hold only the ``telemetry:write`` scope
and never receive a user JWT.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import get_args

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, Header, Request, WebSocket
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .deps import get_db
from .errors import APIError
from .models import RevokedToken, TechnicalEmitter, User
from .schemas import Role, Timestamp

ALLOWED_ROLES = set(get_args(Role))
READ_ROLES = frozenset(ALLOWED_ROLES)
OPERATIONAL_ROLES = frozenset({"admin", "operator"})
ADMIN_ROLES = frozenset({"admin"})
EMITTER_TELEMETRY_SCOPE = "telemetry:write"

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
    token = jwt.encode(
        payload, settings.resolved_jwt_secret(), algorithm=settings.jwt_algorithm
    )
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
        raise APIError(
            401, "UNAUTHENTICATED", "Token ausente, inválido o expirado."
        ) from exc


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

    jti = claims.get("jti")
    if not isinstance(jti, str) or not jti:
        raise APIError(401, "UNAUTHENTICATED", "Token inválido.")

    revoked = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if revoked is not None:
        raise APIError(401, "UNAUTHENTICATED", "La sesión ha sido revocada.")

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
            raise APIError(
                403, "FORBIDDEN", "El rol del usuario no permite esta operación."
            )
        return user

    return dependency


@dataclass(frozen=True)
class TelemetryPrincipal:
    """Authenticated writer of telemetry: a user or an independent emitter."""

    kind: str
    user: User | None = None
    emitter: TechnicalEmitter | None = None

    @property
    def source_prefix(self) -> str | None:
        return f"{self.emitter.code}:" if self.emitter is not None else None


def authenticate_emitter(db: Session, token: str) -> TechnicalEmitter:
    """Validate ``<code>.<secret>`` against an active technical emitter."""
    code, separator, secret = token.partition(".")
    if not separator or not code or not secret:
        raise APIError(401, "UNAUTHENTICATED", "Credencial de emisor inválida.")
    emitter = db.scalar(
        select(TechnicalEmitter).where(
            TechnicalEmitter.code == code,
            TechnicalEmitter.is_active.is_(True),
        )
    )
    if emitter is None or not verify_password(secret, emitter.key_hash):
        raise APIError(401, "UNAUTHENTICATED", "Credencial de emisor inválida.")
    if EMITTER_TELEMETRY_SCOPE not in (emitter.scopes or []):
        raise APIError(403, "FORBIDDEN", "El emisor no tiene el permiso requerido.")
    emitter.last_used_at = datetime.now(timezone.utc)
    db.commit()
    return emitter


def get_telemetry_principal(
    request: Request,
    db: Session = Depends(get_db),
    emitter_token: str | None = Header(default=None, alias="X-Emitter-Token"),
) -> TelemetryPrincipal:
    """Allow an operator/admin user or a technical emitter with telemetry scope.

    The emitter header is checked first so a bot never needs a user session.
    """
    if emitter_token:
        emitter = authenticate_emitter(db, emitter_token)
        return TelemetryPrincipal(kind="emitter", emitter=emitter)
    user = get_current_user(request, db)
    if not OPERATIONAL_ROLES.intersection(set(user.roles or [])):
        raise APIError(
            403, "FORBIDDEN", "El rol del usuario no permite esta operación."
        )
    return TelemetryPrincipal(kind="user", user=user)


def authenticate_websocket(
    websocket: WebSocket, db: Session
) -> tuple[User, datetime, str] | None:
    """Authenticate a WebSocket and reject revoked JWTs."""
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
        expires_at = datetime.fromtimestamp(int(claims["exp"]), tz=timezone.utc)
        jti = claims.get("jti")
        if not isinstance(jti, str) or not jti:
            return None
    except (APIError, KeyError, TypeError, ValueError, OSError):
        return None

    revoked = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if revoked is not None:
        return None

    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        return None

    return user, expires_at, jti


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


__all__ = [
    "ADMIN_ROLES",
    "ALLOWED_ROLES",
    "EMITTER_TELEMETRY_SCOPE",
    "OPERATIONAL_ROLES",
    "READ_ROLES",
    "TelemetryPrincipal",
    "Timestamp",
    "authenticate_emitter",
    "authenticate_websocket",
    "create_access_token",
    "decode_access_token",
    "get_current_user",
    "get_telemetry_principal",
    "hash_password",
    "require_roles",
    "utcnow",
    "verify_password",
]
