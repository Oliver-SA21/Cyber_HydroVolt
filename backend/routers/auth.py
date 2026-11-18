"""AUTH-01 and AUTH-02."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import User
from ..schemas import LoginRequest, TokenData, TokenResponse, UserEnvelope, UserOut
from ..security import create_access_token, get_current_user, verify_password

router = APIRouter(tags=["auth"])


@router.post("/auth/token", response_model=TokenResponse, operation_id="AUTH-01")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        # Generic response: do not reveal whether the username exists.
        raise APIError(401, "UNAUTHENTICATED", "Credenciales inválidas.")

    settings = request.app.state.settings
    token, expires_in = create_access_token(user, settings)
    user.last_login_at = datetime.now(timezone.utc)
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


@router.get("/auth/me", response_model=UserEnvelope, operation_id="AUTH-02")
def me(user: User = Depends(get_current_user)) -> UserEnvelope:
    return UserEnvelope(data=UserOut.model_validate(user))
