"""Telemetry ingestion with per-sensor idempotency."""

from __future__ import annotations

import math
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..errors import APIError
from ..models import Measurement, Sensor
from ..schemas import BatchResultData, MeasurementBatch, MeasurementOut
from .analysis import analyze_measurement
from .outbox import enqueue


def ingest_measurements(
    db: Session,
    batch: MeasurementBatch,
    settings: Settings,
) -> BatchResultData:
    sensor_ids = {item.sensor_id for item in batch.measurements}
    sensors = {
        sensor.id: sensor
        for sensor in db.scalars(select(Sensor).where(Sensor.id.in_(sensor_ids)))
    }

    # Atomic validation: a rejected item rejects the whole batch, matching the
    # documented proposal while partial policy remains undecided.
    details: list[dict] = []
    for index, item in enumerate(batch.measurements):
        sensor = sensors.get(item.sensor_id)
        if sensor is None:
            details.append({"field": f"measurements.{index}.sensor_id", "issue": "Sensor inexistente."})
            continue
        if sensor.status != "active":
            details.append({"field": f"measurements.{index}.sensor_id", "issue": "Sensor no activo."})
        if item.unit != sensor.unit:
            details.append(
                {
                    "field": f"measurements.{index}.unit",
                    "issue": f"Unidad incompatible; se esperaba {sensor.unit}.",
                }
            )
        if not math.isfinite(item.value):
            details.append(
                {"field": f"measurements.{index}.value", "issue": "Debe ser un número finito."}
            )
    if details:
        raise APIError(422, "VALIDATION_ERROR", "La solicitud no es válida.", details)

    accepted = duplicates = 0
    measurement_ids: list[uuid.UUID] = []
    created: list[Measurement] = []
    for item in batch.measurements:
        existing = db.scalar(
            select(Measurement).where(
                Measurement.sensor_id == item.sensor_id,
                Measurement.source_id == item.source_id,
            )
        )
        if existing is not None:
            duplicates += 1
            continue
        measurement = Measurement(
            sensor_id=item.sensor_id,
            observed_at=item.observed_at,
            value=item.value,
            unit=item.unit,
            source_id=item.source_id,
            sequence=item.sequence,
            quality="valid",
        )
        db.add(measurement)
        db.flush()
        created.append(measurement)
        measurement_ids.append(measurement.id)
        accepted += 1
        enqueue(
            db,
            "telemetry.measurement",
            measurement.id,
            {
                "measurement": MeasurementOut.model_validate(measurement).model_dump(
                    mode="json"
                )
            },
        )

    db.commit()

    # Analysis happens only after persistence and commit.
    for measurement in created:
        analyze_measurement(db, measurement, settings)

    return BatchResultData(
        accepted=accepted,
        duplicates=duplicates,
        rejected=0,
        measurement_ids=measurement_ids,
    )
