"""Pydantic request/response schemas mirroring ``docs/08_api/openapi.yaml``."""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    WithJsonSchema,
    field_validator,
    model_validator,
)


def _ensure_utc(value: datetime | str) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _serialize_utc(value: datetime) -> str:
    return _ensure_utc(value).isoformat().replace("+00:00", "Z")


Timestamp = Annotated[
    datetime,
    BeforeValidator(_ensure_utc),
    PlainSerializer(_serialize_utc, return_type=str, when_used="json"),
]

Severity = Literal["info", "low", "medium", "high", "critical"]
AlertRisk = Literal["low", "medium", "high", "critical"]
# Approved user roles. Single source of truth for the API contract; the router
# still validates against ``security.ALLOWED_ROLES`` derived from this literal.
Role = Literal["admin", "admin_tic", "operator"]
AlertStatus = Literal["pending", "under_investigation", "attended"]
DeviceStatus = Literal["active", "inactive", "maintenance"]
AnomalyStatus = Literal["new", "reviewed", "dismissed"]
ReportType = Literal["telemetry", "events", "anomalies", "alerts"]
ReportStatus = Literal["queued", "running", "completed", "failed"]
ReportFormat = Literal["json", "csv"]
Channel = Literal["telemetry", "anomalies", "alerts", "events", "simulation"]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Page(BaseModel):
    limit: int
    offset: int
    total: int


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[dict[str, Any]] = Field(default_factory=list)
    request_id: uuid.UUID


class ErrorResponse(BaseModel):
    error: ErrorBody


# ---------------------------------------------------------------------------
# Auth and users
# ---------------------------------------------------------------------------
class LoginRequest(StrictModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class TokenData(ORMModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class TokenResponse(ORMModel):
    data: TokenData

class LogoutData(ORMModel):
    revoked: bool = True


class LogoutResponse(ORMModel):
    data: LogoutData



class UserOut(ORMModel):
    id: uuid.UUID
    username: str
    display_name: str
    roles: list[str]
    is_active: bool
    created_at: Timestamp
    updated_at: Timestamp


class UserEnvelope(ORMModel):
    data: UserOut


class UserList(ORMModel):
    data: list[UserOut]
    page: Page


class UserCreate(StrictModel):
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)
    roles: list[Role] = Field(min_length=1)


class UserPatch(StrictModel):
    # Non-nullable per the canonical contract: an explicit ``null`` must be a
    # 422 instead of a silent no-op. Omission still means "no change".
    display_name: str = Field(default=None, max_length=120)
    is_active: bool = Field(default=None)
    # A user without roles cannot pass any authorization check; the database
    # enforces the same rule with ``ck_users_roles_allowed`` (PostgreSQL).
    roles: list[Role] = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("Debe indicar al menos un campo.")
        return self


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------
class DeviceOut(ORMModel):
    id: uuid.UUID
    code: str
    name: str
    description: str | None
    status: str
    created_at: Timestamp
    updated_at: Timestamp


class DeviceEnvelope(ORMModel):
    data: DeviceOut


class DeviceList(ORMModel):
    data: list[DeviceOut]
    page: Page


class DeviceCreate(StrictModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default=None, max_length=500)
    status: DeviceStatus = "active"


class DevicePatch(StrictModel):
    # ``description`` is the only nullable field: it can be cleared explicitly.
    name: str = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    status: DeviceStatus = Field(default=None)

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("Debe indicar al menos un campo.")
        return self


class SensorOut(ORMModel):
    id: uuid.UUID
    device_id: uuid.UUID
    code: str
    name: str
    measurement_type: str
    unit: str
    status: str
    created_at: Timestamp
    updated_at: Timestamp


class SensorEnvelope(ORMModel):
    data: SensorOut


class SensorList(ORMModel):
    data: list[SensorOut]
    page: Page


class SensorCreate(StrictModel):
    device_id: uuid.UUID
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=120)
    measurement_type: str
    unit: str = Field(min_length=1, max_length=24)
    status: DeviceStatus = "active"


class SensorPatch(StrictModel):
    name: str = Field(default=None, max_length=120)
    status: DeviceStatus = Field(default=None)

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.model_fields_set:
            raise ValueError("Debe indicar al menos un campo.")
        return self


# ---------------------------------------------------------------------------
# Telemetry
# ---------------------------------------------------------------------------
class MeasurementInput(StrictModel):
    sensor_id: uuid.UUID
    observed_at: Timestamp
    value: float
    unit: str
    source_id: str = Field(min_length=1, max_length=128)
    sequence: int = Field(default=None, ge=0)

    @field_validator("value")
    @classmethod
    def finite_value(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("Debe ser un número finito.")
        return value


class MeasurementBatch(StrictModel):
    """Batch envelope. Only the envelope is validated here.

    Each item is validated individually by ``ingest_measurements`` against
    ``MeasurementInput`` so that one bad record cannot reject the others; the
    documented item schema is ``MeasurementInput`` (inlined in the schema).
    """

    measurements: list[
        Annotated[Any, WithJsonSchema(MeasurementInput.model_json_schema())]
    ] = Field(min_length=1, max_length=500)


class MeasurementOut(ORMModel):
    id: uuid.UUID
    sensor_id: uuid.UUID
    observed_at: Timestamp
    received_at: Timestamp
    value: float
    unit: str
    source_id: str
    sequence: int | None
    quality: str


class MeasurementEnvelope(ORMModel):
    data: MeasurementOut


class MeasurementList(ORMModel):
    data: list[MeasurementOut]
    page: Page


class RecordRef(BaseModel):
    """Position of a record inside the submitted batch (0-based)."""

    index: int
    sensor_id: str | None = None
    source_id: str | None = None


class RecordIssue(RecordRef):
    """A record that was not persisted, with a machine code and a reason."""

    code: str
    reason: str


class BatchResultData(BaseModel):
    """Per-record outcome of a telemetry batch.

    Every submitted record lands in exactly one bucket:

    * ``accepted``: confirmed persisted in PostgreSQL (``measurement_ids``).
    * ``pending``: valid, kept in the local spool, NOT yet in PostgreSQL.
    * ``duplicates``: already stored or repeated in the batch; skipped.
    * ``rejected``: invalid; never stored.
    * ``not_stored``: valid but could not be kept anywhere (retry later).
    """

    accepted: int
    duplicates: int
    rejected: int
    measurement_ids: list[uuid.UUID]
    pending: int = 0
    not_stored: int = 0
    rejections: list[RecordIssue] = Field(default_factory=list)
    duplicate_items: list[RecordIssue] = Field(default_factory=list)
    pending_items: list[RecordRef] = Field(default_factory=list)
    unstored_items: list[RecordIssue] = Field(default_factory=list)


class BatchResult(BaseModel):
    data: BatchResultData


# ---------------------------------------------------------------------------
# Events and anomalies
# ---------------------------------------------------------------------------
class EventBase(StrictModel):
    event_type: str = Field(max_length=80)
    occurred_at: Timestamp
    severity: Severity
    description: str = Field(min_length=1, max_length=2000)
    # Non-nullable in the canonical contract; omission means "not provided".
    source: str = Field(default=None, max_length=128)
    device_id: uuid.UUID = Field(default=None)
    metadata: dict[str, Any] = Field(default=None)


class EventCreate(EventBase):
    pass


class EventOut(ORMModel):
    id: uuid.UUID
    event_type: str
    occurred_at: Timestamp
    recorded_at: Timestamp
    severity: str
    description: str
    source: str | None
    device_id: uuid.UUID | None
    metadata: dict[str, Any] | None = Field(
        default=None, validation_alias="event_metadata", serialization_alias="metadata"
    )
    created_by: uuid.UUID | None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class EventEnvelope(ORMModel):
    data: EventOut


class EventList(ORMModel):
    data: list[EventOut]
    page: Page


class AnomalyOut(ORMModel):
    id: uuid.UUID
    sensor_id: uuid.UUID
    measurement_id: uuid.UUID | None
    detected_at: Timestamp
    score: float
    detector: str
    model_version: str | None
    status: str
    explanation: str | None


class AnomalyEnvelope(ORMModel):
    data: AnomalyOut


class AnomalyList(ORMModel):
    data: list[AnomalyOut]
    page: Page


# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------
class AlertOut(ORMModel):
    id: uuid.UUID
    severity: str
    status: str
    title: str
    description: str
    created_at: Timestamp
    updated_at: Timestamp
    source_event_id: uuid.UUID | None
    source_anomaly_id: uuid.UUID | None
    resolution_note: str | None


class AlertEnvelope(ORMModel):
    data: AlertOut


class AlertList(ORMModel):
    data: list[AlertOut]
    page: Page


class AlertPatch(StrictModel):
    status: Literal["under_investigation", "attended"]
    resolution_note: str = Field(default=None, min_length=1, max_length=1000)


class AlertStatusChangeOut(ORMModel):
    id: uuid.UUID
    alert_id: uuid.UUID
    previous_status: str
    new_status: str
    changed_by: uuid.UUID
    changed_at: Timestamp


class AlertStatusChangeList(ORMModel):
    data: list[AlertStatusChangeOut]
    page: Page


class AlertObservationOut(ORMModel):
    id: uuid.UUID
    alert_id: uuid.UUID
    content: str
    author_id: uuid.UUID
    created_at: Timestamp


class AlertObservationEnvelope(ORMModel):
    data: AlertObservationOut


class AlertObservationList(ORMModel):
    data: list[AlertObservationOut]
    page: Page


class AlertObservationCreate(StrictModel):
    content: str = Field(min_length=1)


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
class ReportCreate(StrictModel):
    report_type: ReportType
    from_: Timestamp = Field(alias="from")
    to: Timestamp
    filters: dict[str, Any] = Field(default=None)
    format: ReportFormat = "json"

    @model_validator(mode="after")
    def valid_range(self):
        if self.from_ > self.to:
            raise ValueError("`from` debe ser anterior a `to`.")
        return self


class ReportOut(ORMModel):
    id: uuid.UUID
    report_type: str
    status: str
    created_at: Timestamp
    updated_at: Timestamp


class ReportEnvelope(ORMModel):
    data: ReportOut


class ReportList(ORMModel):
    data: list[ReportOut]
    page: Page


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------
class SimulationStart(StrictModel):
    scenario_id: uuid.UUID | None = None
    interval_ms: int = Field(default=5000, ge=1000, le=60000)


class SimulationOut(ORMModel):
    enabled: bool
    status: str
    scenario_id: uuid.UUID | None
    updated_at: Timestamp


class SimulationEnvelope(ORMModel):
    data: SimulationOut
