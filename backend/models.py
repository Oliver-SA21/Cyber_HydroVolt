"""SQLAlchemy ORM models (modelo de datos definitivo, decisión 18).

PostgreSQL is the target database and the single relational source of truth;
SQLite is used only by the automated tests through an in-memory engine.
Database-level checks mirror the documented enums so invalid states cannot be
persisted by a bug in a router or service.

Model decision (see ``docs/09_database/modelo_definitivo.md``): the executable
model is this UUID ORM, managed exclusively by Alembic. The 45-table physical
script of the former ``Jonathan_240603`` branch is kept only as archived
reference (``docs/09_database/sql/legacy``); it is not a source of schema.

Changes of revision ``d41a7e9c3b58`` over the previous ORM, all additive or
relaxing so that the existing services and routers keep working unchanged:

* ``Sensor.replaces_sensor_id``: explicit historical link to the replaced
  sensor (approved decision "un sensor sustituido tiene identidad propia y una
  relación histórica explícita con el sensor anterior").
* ``Anomaly``: uniqueness moves from ``measurement_id`` alone to
  ``(measurement_id, detector, model_version)`` so that independent modules or
  later model versions can store their own result without overwriting the
  previous one (approved AI decisions). ``analysis.py`` still creates a single
  result per measurement.
* ``AlertStatusChange``: a transition must change the status.
* Composite indexes for the history queries of RF-11, RF-16, RF-25 and RF-30;
  indexes that were strict prefixes of another index were removed.

PostgreSQL-only protections (immutability triggers and the role whitelist
check) live in the migration, not here, because SQLite cannot express them.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    username: Mapped[str] = mapped_column(
        String(80), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    roles: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class RevokedToken(Base):
    """Persisted JWT revocation records."""

    __tablename__ = "revoked_tokens"

    jti: Mapped[str] = mapped_column(String(36), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    revoked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class TechnicalEmitter(TimestampMixin, Base):
    """Independent technical principal used by simulator bots.

    Bots authenticate with a code plus a secret and receive only the
    ``telemetry:write`` scope. They never receive a user JWT and never write
    directly to PostgreSQL or MongoDB. There is deliberately no per-bot
    administration endpoint; provisioning is done by seed/configuration.
    """

    __tablename__ = "technical_emitters"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    key_hash: Mapped[str] = mapped_column(Text, nullable=False)
    scopes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class Device(TimestampMixin, Base):
    __tablename__ = "devices"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'inactive', 'maintenance')",
            name="ck_devices_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)

    sensors: Mapped[list["Sensor"]] = relationship(back_populates="device")


class Sensor(TimestampMixin, Base):
    __tablename__ = "sensors"
    __table_args__ = (
        UniqueConstraint("device_id", "code", name="uq_sensor_device_code"),
        CheckConstraint(
            "status IN ('active', 'inactive', 'maintenance')",
            name="ck_sensors_status",
        ),
        CheckConstraint(
            "replaces_sensor_id IS NULL OR replaces_sensor_id <> id",
            name="ck_sensors_not_self_replacement",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    # The (device_id, code) unique constraint already serves lookups by device.
    device_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("devices.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    measurement_type: Mapped[str] = mapped_column(String(80), nullable=False)
    unit: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    # Historical link to the sensor this one replaced (it keeps its own identity).
    replaces_sensor_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sensors.id"), nullable=True, index=True
    )

    device: Mapped[Device] = relationship(back_populates="sensors")
    measurements: Mapped[list["Measurement"]] = relationship(back_populates="sensor")


class Measurement(Base):
    __tablename__ = "measurements"
    __table_args__ = (
        UniqueConstraint("sensor_id", "source_id", name="uq_measurement_sensor_source"),
        Index("ix_measurements_sensor_observed", "sensor_id", "observed_at"),
        CheckConstraint(
            "quality IN ('valid', 'invalid', 'suspect')",
            name="ck_measurements_quality",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    # sensor_id is the leading column of uq_measurement_sensor_source and of
    # ix_measurements_sensor_observed, so it needs no index of its own.
    sensor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sensors.id"), nullable=False
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(24), nullable=False)
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    sequence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quality: Mapped[str] = mapped_column(String(16), default="valid", nullable=False)

    sensor: Mapped[Sensor] = relationship(back_populates="measurements")


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_device_occurred", "device_id", "occurred_at"),
        Index("ix_events_type_occurred", "event_type", "occurred_at"),
        CheckConstraint(
            "severity IN ('info', 'low', 'medium', 'high', 'critical')",
            name="ck_events_severity",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    description: Mapped[str] = mapped_column(String(2000), nullable=False)
    source: Mapped[str | None] = mapped_column(String(128), nullable=True)
    device_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("devices.id"), nullable=True
    )
    event_metadata: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class Anomaly(Base):
    __tablename__ = "anomalies"
    __table_args__ = (
        # One result per (measurement, module/detector, model version): results of
        # different modules or versions coexist and are never overwritten.
        Index(
            "uq_anomaly_measurement_detector_version",
            "measurement_id",
            "detector",
            func.coalesce(text("model_version"), text("''")),
            unique=True,
        ),
        Index("ix_anomalies_sensor_detected", "sensor_id", "detected_at"),
        CheckConstraint(
            "status IN ('new', 'reviewed', 'dismissed')",
            name="ck_anomalies_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    sensor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sensors.id"), nullable=False
    )
    measurement_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("measurements.id"), nullable=True
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    detector: Mapped[str] = mapped_column(String(80), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="new", nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_status_created", "status", "created_at"),
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_alerts_severity",
        ),
        CheckConstraint(
            "status IN ('pending', 'under_investigation', 'attended')",
            name="ck_alerts_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    severity: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    source_event_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("events.id"), nullable=True
    )
    source_anomaly_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("anomalies.id"), nullable=True, unique=True
    )
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class AlertStatusChange(Base):
    __tablename__ = "alert_status_changes"
    __table_args__ = (
        CheckConstraint(
            "previous_status IN ('pending', 'under_investigation', 'attended')",
            name="ck_alert_status_changes_previous",
        ),
        CheckConstraint(
            "new_status IN ('pending', 'under_investigation', 'attended')",
            name="ck_alert_status_changes_new",
        ),
        CheckConstraint(
            "previous_status <> new_status",
            name="ck_alert_status_changes_distinct",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    alert_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("alerts.id"), nullable=False, index=True
    )
    previous_status: Mapped[str] = mapped_column(String(24), nullable=False)
    new_status: Mapped[str] = mapped_column(String(24), nullable=False)
    changed_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class AlertObservation(Base):
    __tablename__ = "alert_observations"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    alert_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("alerts.id"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        Index("ix_reports_status_created", "status", "created_at"),
        CheckConstraint(
            "report_type IN ('telemetry', 'events', 'anomalies', 'alerts')",
            name="ck_reports_type",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')",
            name="ck_reports_status",
        ),
        CheckConstraint("format IN ('json', 'csv')", name="ck_reports_format"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    report_type: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="queued", nullable=False)
    parameters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    format: Mapped[str] = mapped_column(String(8), default="json", nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    failure_code: Mapped[str | None] = mapped_column(String(64), nullable=True)


class OutboxMessage(Base):
    __tablename__ = "outbox_messages"
    __table_args__ = (
        Index("ix_outbox_messages_available_at", "available_at"),
        CheckConstraint("attempts >= 0", name="ck_outbox_messages_attempts"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    aggregate_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    available_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class SimulationState(Base):
    __tablename__ = "simulation_state"
    __table_args__ = (
        CheckConstraint(
            "status IN ('stopped', 'running')", name="ck_simulation_state_status"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    enabled: Mapped[bool] = mapped_column(Boolean(), default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="stopped", nullable=False)
    scenario_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    interval_ms: Mapped[int] = mapped_column(Integer, default=5000, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
