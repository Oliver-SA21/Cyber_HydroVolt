"""USER-01 to USER-04. Approved roles are admin, admin_tic and operator."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import User
from ..routers.common import Pagination, pagination
from ..schemas import (
    UserCreate,
    UserEnvelope,
    UserList,
    UserOut,
    UserPatch,
)
from ..security import ALLOWED_ROLES, hash_password, require_roles

router = APIRouter(prefix="/users", tags=["users"])

require_admin = require_roles("admin")


def _validate_roles(roles: list[str]) -> None:
    if not roles:
        raise APIError(
            422,
            "VALIDATION_ERROR",
            "La solicitud no es válida.",
            [{"field": "roles", "issue": "El usuario debe tener al menos un rol."}],
        )
    unknown = sorted(set(roles) - ALLOWED_ROLES)
    if unknown:
        raise APIError(
            422,
            "VALIDATION_ERROR",
            "La solicitud no es válida.",
            [{"field": "roles", "issue": f"Roles no permitidos: {', '.join(unknown)}."}],
        )


@router.get("", response_model=UserList, operation_id="USER-01")
def list_users(
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> UserList:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    rows = db.scalars(
        select(User).order_by(User.username).limit(page.limit).offset(page.offset)
    )
    return UserList(
        data=[UserOut.model_validate(row) for row in rows], page=page.page(total)
    )


@router.post(
    "",
    response_model=UserEnvelope,
    status_code=status.HTTP_201_CREATED,
    operation_id="USER-02",
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> UserEnvelope:
    _validate_roles(payload.roles)
    if db.scalar(select(User.id).where(User.username == payload.username)) is not None:
        raise APIError(409, "CONFLICT", "El nombre de usuario ya existe.")
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
        roles=list(dict.fromkeys(payload.roles)),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserEnvelope(data=UserOut.model_validate(user))


def _get_user(db: Session, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise APIError(404, "NOT_FOUND", "Usuario no encontrado.")
    return user


@router.get("/{user_id}", response_model=UserEnvelope, operation_id="USER-03")
def get_user(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> UserEnvelope:
    return UserEnvelope(data=UserOut.model_validate(_get_user(db, user_id)))


@router.patch("/{user_id}", response_model=UserEnvelope, operation_id="USER-04")
def update_user(
    user_id: uuid.UUID,
    payload: UserPatch,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> UserEnvelope:
    user = _get_user(db, user_id)
    if payload.roles is not None:
        _validate_roles(payload.roles)
        user.roles = list(dict.fromkeys(payload.roles))
    if payload.display_name is not None:
        user.display_name = payload.display_name
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return UserEnvelope(data=UserOut.model_validate(user))
