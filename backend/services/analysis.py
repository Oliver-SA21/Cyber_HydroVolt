"""Telemetry analysis with a reproducible robust-score detector.

The score and thresholds are an implementation proposal for the academic
prototype. They are not approved physical thresholds and do not prove an
attack; every alert still requires human review.
"""

from __future__ import annotations

import logging
import math
import uuid

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import Alert, Anomaly, Measurement, Sensor
from ..mongodb import build_analysis_document
from ..schemas import AlertOut, AnomalyOut
from .outbox import enqueue

logger = logging.getLogger(__name__)


def _risk_for_score(score: float) -> str:
    # Provisional mapping from the robust score to the four RF-23 risk levels.
    if score >= 6.0:
        return "critical"
    if score >= 5.0:
        return "high"
    if score >= 4.0:
        return "medium"
    return "low"


def _payload(model) -> dict:
    return model.model_dump(mode="json")


def analyze_measurement(
    db: Session,
    measurement: Measurement,
    settings: Settings,
    mongo_store=None,
) -> tuple[Anomaly | None, Alert | None]:
    existing = db.scalar(select(Anomaly).where(Anomaly.measurement_id == measurement.id))
    if existing is not None:
        return existing, None

    history = list(
        db.scalars(
            select(Measurement)
            .where(
                Measurement.sensor_id == measurement.sensor_id,
                Measurement.id != measurement.id,
                Measurement.observed_at <= measurement.observed_at,
            )
            .order_by(Measurement.observed_at.desc())
            .limit(settings.anomaly_window)
        )
    )
    if len(history) < settings.anomaly_min_samples:
        return None, None

    series = pd.Series([row.value for row in history], dtype="float64")
    median = float(series.median())
    mad = float((series - median).abs().median())
    if mad > 0:
        score = float(0.6745 * abs(measurement.value - median) / mad)
    else:
        std = float(series.std(ddof=0))
        score = float(abs(measurement.value - median) / std) if std > 0 else 0.0
    if not math.isfinite(score) or score <= settings.anomaly_score_threshold:
        return None, None

    sensor = db.get(Sensor, measurement.sensor_id)
    anomaly = Anomaly(
        sensor_id=measurement.sensor_id,
        measurement_id=measurement.id,
        score=round(score, 6),
        detector="robust_zscore",
        model_version="1",
        status="new",
        explanation=(
            f"Valor {measurement.value} {measurement.unit} fuera del patrón reciente "
            f"(mediana {median:.6g}, MAD {mad:.6g}, score {score:.3f})."
        ),
    )
    db.add(anomaly)
    db.flush()

    risk = _risk_for_score(score)
    sensor_name = sensor.name if sensor else str(measurement.sensor_id)
    alert = Alert(
        severity=risk,
        status="pending",
        title=f"Anomalía en {sensor_name}",
        description=(
            f"Medición {measurement.value} {measurement.unit} del sensor {sensor_name} "
            f"clasificada como anómala por el detector robusto (score {score:.3f}). "
            "Requiere revisión humana; una anomalía estadística no demuestra un ataque."
        ),
        source_anomaly_id=anomaly.id,
    )
    db.add(alert)
    db.flush()

    enqueue(
        db,
        "anomaly.created",
        anomaly.id,
        {"anomaly": _payload(AnomalyOut.model_validate(anomaly))},
    )
    enqueue(
        db,
        "alert.created",
        alert.id,
        {"alert": _payload(AlertOut.model_validate(alert))},
    )
    db.commit()

    if mongo_store is not None and getattr(mongo_store, "enabled", False):
        try:
            mongo_store.save_analysis_context_sync(
                build_analysis_document(
                    anomaly,
                    measurement,
                    sensor,
                    {
                        "samples": len(history),
                        "median": median,
                        "mad": mad,
                        "threshold": settings.anomaly_score_threshold,
                    },
                )
            )
        except Exception:
            # MongoDB is complementary: a document-store failure must not lose
            # the relational anomaly or alert that were already committed.
            logger.warning(
                "MongoDB analysis context was not stored for anomaly %s",
                anomaly.id,
                exc_info=True,
            )

    return anomaly, alert


def analyze_pending_measurements(
    db: Session,
    measurements: list[Measurement],
    settings: Settings,
    mongo_store=None,
) -> list[tuple[Anomaly | None, Alert | None]]:
    return [
        analyze_measurement(db, measurement, settings, mongo_store=mongo_store)
        for measurement in measurements
    ]
