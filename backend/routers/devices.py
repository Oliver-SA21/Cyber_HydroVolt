"""DEV-01 to DEV-04. Fictitious devices only; nothing here controls real equipment."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import Device, User
from ..routers.common import Pagination, pagination
from ..schemas import (
    DeviceCreate,
    DeviceEnvelope,
    DeviceList,
    DeviceOut,
    DevicePatch,
)
from ..security import get_current_user, require_roles

router = APIRouter(prefix="/devices", tags=["devices"])

require_operator = require_roles("admin", "operator")


@router.get("", response_model=DeviceList, operation_id="DEV-01")
def list_devices(
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> DeviceList:
    total = db.scalar(select(func.count()).select_from(Device)) or 0
    rows = db.scalars(
        select(Device).order_by(Device.code).limit(page.limit).offset(page.offset)
    )
    return DeviceList(
        data=[DeviceOut.model_validate(row) for row in rows], page=page.page(total)
    )


@router.post(
    "",
    response_model=DeviceEnvelope,
    status_code=status.HTTP_201_CREATED,
    operation_id="DEV-02",
)
def create_device(
    payload: DeviceCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator),
) -> DeviceEnvelope:
    if db.scalar(select(Device.id).where(Device.code == payload.code)) is not None:
        raise APIError(409, "CONFLICT", "El código de dispositivo ya existe.")
    device = Device(
        code=payload.code,
        name=payload.name,
        description=payload.description,
        status=payload.status,
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return DeviceEnvelope(data=DeviceOut.model_validate(device))


def _get_device(db: Session, device_id: uuid.UUID) -> Device:
    device = db.get(Device, device_id)
    if device is None:
        raise APIError(404, "NOT_FOUND", "Dispositivo no encontrado.")
    return device


@router.get("/{device_id}", response_model=DeviceEnvelope, operation_id="DEV-03")
def get_device(
    device_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> DeviceEnvelope:
    return DeviceEnvelope(data=DeviceOut.model_validate(_get_device(db, device_id)))


@router.patch("/{device_id}", response_model=DeviceEnvelope, operation_id="DEV-04")
def update_device(
    device_id: uuid.UUID,
    payload: DevicePatch,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator),
) -> DeviceEnvelope:
    device = _get_device(db, device_id)
    if payload.name is not None:
        device.name = payload.name
    if "description" in payload.model_fields_set:
        device.description = payload.description
    if payload.status is not None:
        device.status = payload.status
    db.commit()
    db.refresh(device)
    return DeviceEnvelope(data=DeviceOut.model_validate(device))
