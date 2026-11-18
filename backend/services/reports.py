"""Synchronous report generation behind a queued REST task."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Alert, Anomaly, Event, Measurement, Report, Sensor
from ..schemas import AlertOut, AnomalyOut, EventOut, MeasurementOut


def _dump(model) -> dict:
    return model.model_dump(mode="json")


def _parse_dt(value) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _rows_for(db: Session, report: Report) -> list[dict]:
    params = report.parameters or {}
    start = _parse_dt(params["from"])
    end = _parse_dt(params["to"])
    filters = params.get("filters") or {}
    report_type = report.report_type

    if report_type == "telemetry":
        stmt = select(Measurement).where(
            Measurement.observed_at >= start, Measurement.observed_at <= end
        )
        sensor_id = filters.get("sensor_id")
        if sensor_id:
            stmt = stmt.where(Measurement.sensor_id == uuid.UUID(str(sensor_id)))
        device_id = filters.get("device_id")
        if device_id:
            stmt = stmt.join(Sensor, Sensor.id == Measurement.sensor_id).where(
                Sensor.device_id == uuid.UUID(str(device_id))
            )
        stmt = stmt.order_by(Measurement.observed_at.asc())
        return [_dump(MeasurementOut.model_validate(row)) for row in db.scalars(stmt)]

    if report_type == "events":
        stmt = select(Event).where(
            Event.occurred_at >= start, Event.occurred_at <= end
        )
        for field, column in (("device_id", Event.device_id), ("event_type", Event.event_type), ("severity", Event.severity)):
            value = filters.get(field)
            if value:
                stmt = stmt.where(column == (uuid.UUID(str(value)) if field == "device_id" else value))
        stmt = stmt.order_by(Event.occurred_at.asc())
        return [_dump(EventOut.model_validate(row)) for row in db.scalars(stmt)]

    if report_type == "anomalies":
        stmt = select(Anomaly).where(
            Anomaly.detected_at >= start, Anomaly.detected_at <= end
        )
        sensor_id = filters.get("sensor_id")
        if sensor_id:
            stmt = stmt.where(Anomaly.sensor_id == uuid.UUID(str(sensor_id)))
        stmt = stmt.order_by(Anomaly.detected_at.asc())
        return [_dump(AnomalyOut.model_validate(row)) for row in db.scalars(stmt)]

    if report_type == "alerts":
        stmt = select(Alert).where(
            Alert.created_at >= start, Alert.created_at <= end
        )
        for field, column in (("status", Alert.status), ("severity", Alert.severity)):
            value = filters.get(field)
            if value:
                stmt = stmt.where(column == value)
        stmt = stmt.order_by(Alert.created_at.asc())
        return [_dump(AlertOut.model_validate(row)) for row in db.scalars(stmt)]

    raise ValueError(f"Tipo de reporte no soportado: {report_type}")


def _to_csv(rows: list[dict]) -> str:
    if not rows:
        return ""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()), extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def generate_report(db: Session, report: Report) -> Report:
    report.status = "running"
    db.commit()
    try:
        rows = _rows_for(db, report)
        if report.format == "csv":
            result = {"row_count": len(rows), "csv": _to_csv(rows)}
        else:
            result = {"row_count": len(rows), "rows": rows}
        report.result = result
        report.status = "completed"
        report.failure_code = None
    except Exception:
        db.rollback()
        report = db.get(Report, report.id) or report
        report.status = "failed"
        report.failure_code = "REPORT_GENERATION_ERROR"
    db.commit()
    db.refresh(report)
    return report
