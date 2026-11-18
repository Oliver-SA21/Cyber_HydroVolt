"""SEN-01 to SEN-04. Fictitious sensors attached to a fictitious device."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import Device, Sensor, User
from ..routers.common import Pagination, pagination
from ..schemas import (
    SensorCreate,
    SensorEnvelope,
    SensorList,
    SensorOut,
    SensorPatch,
)
from ..security import get_current_user, require_roles

router = APIRouter(prefix="/sensors", tags=["sensors"])

require_operator = require_roles("admin", "operator")


@router.get("", response_model=SensorList, operation_id="SEN-01")
def list_sensors(
    device_id: uuid.UUID | None = Query(default=None),
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> SensorList:
    statement = select(Sensor)
    count_statement = select(func.count()).select_from(Sensor)
    if device_id is not None:
        statement = statement.where(Sensor.device_id == device_id)
        count_statement = count_statement.where(Sensor.device_id == device_id)
    total = db.scalar(count_statement) or 0
    rows = db.scalars(
        statement.order_by(Sensor.code).limit(page.limit).offset(page.offset)
    )
    return SensorList(
        data=[SensorOut.model_validate(row) for row in rows], page=page.page(total)
    )


@router.post(
    "",
    response_model=SensorEnvelope,
    status_code=status.HTTP_201_CREATED,
    operation_id="SEN-02",
)
def create_sensor(
    payload: SensorCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator),
) -> SensorEnvelope:
    if db.get(Device, payload.device_id) is None:
        raise APIError(404, "NOT_FOUND", "Dispositivo no encontrado.")
    duplicate = db.scalar(
        select(Sensor.id).where(
            Sensor.device_id == payload.device_id, Sensor.code == payload.code
        )
    )
    if duplicate is not None:
        raise APIError(409, "CONFLICT", "El código de sensor ya existe en el dispositivo.")
    sensor = Sensor(
        device_id=payload.device_id,
        code=payload.code,
        name=payload.name,
        measurement_type=payload.measurement_type,
        unit=payload.unit,
        status=payload.status,
    )
    db.add(sensor)
    db.commit()
    db.refresh(sensor)
    return SensorEnvelope(data=SensorOut.model_validate(sensor))


def _get_sensor(db: Session, sensor_id: uuid.UUID) -> Sensor:
    sensor = db.get(Sensor, sensor_id)
    if sensor is None:
        raise APIError(404, "NOT_FOUND", "Sensor no encontrado.")
    return sensor


@router.get("/{sensor_id}", response_model=SensorEnvelope, operation_id="SEN-03")
def get_sensor(
    sensor_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> SensorEnvelope:
    return SensorEnvelope(data=SensorOut.model_validate(_get_sensor(db, sensor_id)))


@router.patch("/{sensor_id}", response_model=SensorEnvelope, operation_id="SEN-04")
def update_sensor(
    sensor_id: uuid.UUID,
    payload: SensorPatch,
    db: Session = Depends(get_db),
    _: User = Depends(require_operator),
) -> SensorEnvelope:
    sensor = _get_sensor(db, sensor_id)
    if payload.name is not None:
        sensor.name = payload.name
    if payload.status is not None:
        sensor.status = payload.status
    db.commit()
    db.refresh(sensor)
    return SensorEnvelope(data=SensorOut.model_validate(sensor))
