"""AUTH-01 to AUTH-03."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import User
from ..schemas import (
    LoginRequest,
    LogoutData,
    LogoutResponse,
    TokenData,
    TokenResponse,
    UserEnvelope,
    UserOut,
)
from ..security import (
    create_access_token,
    cookie_holds_jti,
    get_current_user,
    revoke_token,
    verify_password_or_dummy,
)
from ..services.audit import (
    LOGIN_SUCCEEDED,
    LOGOUT,
    add_access_event,
    record_failed_login,
)

router = APIRouter(tags=["auth"])


@router.post("/auth/token", response_model=TokenResponse, operation_id="AUTH-01")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user = db.scalar(select(User).where(User.username == payload.username))
    password_ok = verify_password_or_dummy(
        payload.password, user.password_hash if user is not None else None
    )
    if user is None or not user.is_active or not password_ok:
        # Generic response: do not reveal whether the username exists.
        record_failed_login(db, payload.username)
        raise APIError(401, "UNAUTHENTICATED", "Credenciales inválidas.")

    settings = request.app.state.settings
    token, expires_in = create_access_token(user, settings)
    user.last_login_at = datetime.now(timezone.utc)
    add_access_event(
        db,
        event_type=LOGIN_SUCCEEDED,
        severity="info",
        description="Inicio de sesión correcto.",
        user_id=user.id,
        metadata={"username": user.username},
    )
    db.commit()
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        max_age=expires_in,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return TokenResponse(data=TokenData(access_token=token, expires_in=expires_in))


@router.post("/auth/logout", response_model=LogoutResponse, operation_id="AUTH-03")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> LogoutResponse:
    """RF-02: revoke ONLY the session that authenticated this request.

    ``get_current_user`` already rejected missing, expired, malformed and revoked
    tokens with 401 and left the claims of the credential it accepted in
    ``request.state``. Only that ``jti`` is revoked, once. Other sessions of the
    same user (other tokens, other devices, a different JWT in the cookie) keep
    working.
    """
    settings = request.app.state.settings
    claims = request.state.auth_claims
    # One transaction: the revocation and its audit event are committed together or
    # not at all. No error is swallowed here: if the audit insert or the commit
    # fails, the exception propagates (the request ends in an error response, the
    # session is rolled back and the token stays valid), so a success is never
    # reported for a revocation that was not committed. ``revoke_token`` tolerates
    # only a duplicate revocation (concurrent logout of the same token), inside its
    # own SAVEPOINT.
    revoke_token(db, claims)
    add_access_event(
        db,
        event_type=LOGOUT,
        severity="info",
        description="Cierre de sesión.",
        user_id=user.id,
        metadata={"username": user.username},
    )
    db.commit()
    # Clear the cookie only if it holds the session that was just closed. A cookie
    # with a different JWT is another session and must keep working.
    if request.state.auth_source == "cookie" or cookie_holds_jti(
        request, settings, claims["jti"]
    ):
        response.delete_cookie(
            key=settings.cookie_name,
            httponly=True,
            samesite="lax",
            secure=settings.cookie_secure,
        )
    return LogoutResponse(data=LogoutData(revoked=True))


@router.get("/auth/me", response_model=UserEnvelope, operation_id="AUTH-02")
def me(user: User = Depends(get_current_user)) -> UserEnvelope:
    return UserEnvelope(data=UserOut.model_validate(user))
