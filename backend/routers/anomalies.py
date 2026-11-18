"""ANO-01 and ANO-02. Read-only anomaly results produced by the detector."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import Anomaly, User
from ..routers.common import Pagination, pagination, validate_range
from ..schemas import AnomalyEnvelope, AnomalyList, AnomalyOut
from ..security import get_current_user

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("", response_model=AnomalyList, operation_id="ANO-01")
def list_anomalies(
    sensor_id: uuid.UUID | None = Query(default=None),
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = Query(default=None),
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AnomalyList:
    validate_range(from_, to)
    statement = select(Anomaly)
    count_statement = select(func.count()).select_from(Anomaly)
    filters = []
    if sensor_id is not None:
        filters.append(Anomaly.sensor_id == sensor_id)
    if from_ is not None:
        filters.append(Anomaly.detected_at >= from_)
    if to is not None:
        filters.append(Anomaly.detected_at <= to)
    if filters:
        statement = statement.where(*filters)
        count_statement = count_statement.where(*filters)
    total = db.scalar(count_statement) or 0
    rows = db.scalars(
        statement.order_by(Anomaly.detected_at.desc(), Anomaly.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return AnomalyList(
        data=[AnomalyOut.model_validate(row) for row in rows], page=page.page(total)
    )


@router.get("/{anomaly_id}", response_model=AnomalyEnvelope, operation_id="ANO-02")
def get_anomaly(
    anomaly_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AnomalyEnvelope:
    anomaly = db.get(Anomaly, anomaly_id)
    if anomaly is None:
        raise APIError(404, "NOT_FOUND", "Anomalía no encontrada.")
    return AnomalyEnvelope(data=AnomalyOut.model_validate(anomaly))
