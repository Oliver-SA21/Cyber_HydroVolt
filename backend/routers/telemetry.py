"""TEL-01 to TEL-03. REST ingestion feeds the same services as the simulator."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import APIError
from ..models import Measurement, Sensor, User
from ..routers.common import Pagination, pagination, validate_range
from ..schemas import (
    BatchResult,
    ErrorResponse,
    MeasurementBatch,
    MeasurementEnvelope,
    MeasurementList,
    MeasurementOut,
)
from ..security import (
    TelemetryPrincipal,
    get_current_user,
    get_telemetry_principal,
)
from ..services.telemetry import ingest_measurements

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


@router.post(
    "/measurements:batch",
    response_model=BatchResult,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="TEL-01",
    responses={
        503: {
            "model": BatchResult | ErrorResponse,
            "description": (
                "Hay registros válidos que no se pudieron guardar ni en PostgreSQL ni en el "
                "spool (`data.not_stored` > 0), o la base de datos no está disponible. "
                "Reintentar el lote es seguro: es idempotente por (sensor_id, source_id)."
            ),
        }
    },
)
def ingest_batch(
    payload: MeasurementBatch,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    principal: TelemetryPrincipal = Depends(get_telemetry_principal),
) -> BatchResult:
    settings = request.app.state.settings
    result = ingest_measurements(
        db,
        payload,
        settings,
        principal=principal,
        mongo_store=getattr(request.app.state, "mongo_store", None),
        spool=getattr(request.app.state, "telemetry_spool", None),
    )
    if result.not_stored:
        # Valid records that nothing could keep: the client must retry them.
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        response.headers["Retry-After"] = str(
            max(1, int(settings.telemetry_spool_replay_seconds))
        )
    return BatchResult(data=result)


@router.get("/measurements", response_model=MeasurementList, operation_id="TEL-02")
def list_measurements(
    sensor_id: uuid.UUID | None = Query(default=None),
    device_id: uuid.UUID | None = Query(default=None),
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = Query(default=None),
    page: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> MeasurementList:
    validate_range(from_, to)
    statement = select(Measurement)
    count_statement = select(func.count()).select_from(Measurement)
    if device_id is not None:
        statement = statement.join(Sensor, Sensor.id == Measurement.sensor_id)
        count_statement = count_statement.join(Sensor, Sensor.id == Measurement.sensor_id)
        statement = statement.where(Sensor.device_id == device_id)
        count_statement = count_statement.where(Sensor.device_id == device_id)
    if sensor_id is not None:
        statement = statement.where(Measurement.sensor_id == sensor_id)
        count_statement = count_statement.where(Measurement.sensor_id == sensor_id)
    if from_ is not None:
        statement = statement.where(Measurement.observed_at >= from_)
        count_statement = count_statement.where(Measurement.observed_at >= from_)
    if to is not None:
        statement = statement.where(Measurement.observed_at <= to)
        count_statement = count_statement.where(Measurement.observed_at <= to)
    total = db.scalar(count_statement) or 0
    rows = db.scalars(
        statement.order_by(Measurement.observed_at.desc(), Measurement.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return MeasurementList(
        data=[MeasurementOut.model_validate(row) for row in rows], page=page.page(total)
    )


@router.get(
    "/measurements/{measurement_id}",
    response_model=MeasurementEnvelope,
    operation_id="TEL-03",
)
def get_measurement(
    measurement_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> MeasurementEnvelope:
    measurement = db.get(Measurement, measurement_id)
    if measurement is None:
        raise APIError(404, "NOT_FOUND", "Medición no encontrada.")
    return MeasurementEnvelope(data=MeasurementOut.model_validate(measurement))
