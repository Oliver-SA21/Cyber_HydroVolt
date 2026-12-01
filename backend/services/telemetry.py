"""Telemetry ingestion: per-record validation, idempotency and a local spool.

Validation is individual. Each record of a batch is classified on its own:

* ``accepted``   persisted in PostgreSQL and committed (the only "stored" state);
* ``pending``    valid, but PostgreSQL was unavailable; kept in the local JSONL
                 spool (``telemetry_spool.py``) and **not** yet persisted;
* ``duplicates`` already stored or repeated inside the batch; skipped;
* ``rejected``   invalid (schema, sensor, unit, emitter prefix, storage refusal);
* ``not_stored`` valid but neither PostgreSQL nor the spool could keep it.

A value outside the operating range is *not* a validation error: it is stored
and left to the analysis stage (anomalies). Idempotency stays based on the
unique constraint ``(sensor_id, source_id)``; a savepoint isolates each insert
so a concurrent duplicate cannot roll back the accepted rows. The spool is
replayed through the same persistence code, so replays cannot create duplicates.
The transactional outbox is unrelated and is still written in the same
transaction as each persisted measurement.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import (
    DBAPIError,
    DisconnectionError,
    IntegrityError,
    InterfaceError,
    OperationalError,
)
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import Measurement, Sensor
from ..schemas import (
    BatchResultData,
    MeasurementBatch,
    MeasurementInput,
    MeasurementOut,
    RecordIssue,
    RecordRef,
)
from ..security import TelemetryPrincipal
from .analysis import analyze_measurement
from .outbox import enqueue
from .telemetry_spool import SPOOL_DISABLED, SpoolEntry, TelemetrySpool

logger = logging.getLogger(__name__)

# Rejection / duplicate codes reported per record.
INVALID_RECORD = "INVALID_RECORD"
UNKNOWN_SENSOR = "UNKNOWN_SENSOR"
INACTIVE_SENSOR = "INACTIVE_SENSOR"
UNIT_MISMATCH = "UNIT_MISMATCH"
SOURCE_PREFIX_FORBIDDEN = "SOURCE_PREFIX_FORBIDDEN"
STORAGE_REJECTED = "STORAGE_REJECTED"
DUPLICATE_IN_BATCH = "DUPLICATE_IN_BATCH"
DUPLICATE_STORED = "DUPLICATE_STORED"


def is_database_unavailable(exc: BaseException) -> bool:
    """True for connectivity-type failures that justify keeping data in the spool."""
    if isinstance(
        exc, (OperationalError, InterfaceError, DisconnectionError, PoolTimeoutError)
    ):
        return True
    return bool(getattr(exc, "connection_invalidated", False))


@dataclass
class Candidate:
    """A structurally valid record waiting to be stored."""

    index: int
    item: MeasurementInput
    catalog_checked: bool = False


@dataclass
class PersistOutcome:
    accepted: list[tuple[Candidate, Measurement]] = field(default_factory=list)
    duplicates: list[tuple[Candidate, str, str]] = field(default_factory=list)
    failed: list[tuple[Candidate, str, str]] = field(default_factory=list)

    def resolved(self) -> set[int]:
        done = {candidate.index for candidate, _ in self.accepted}
        done.update(candidate.index for candidate, _, _ in self.duplicates)
        done.update(candidate.index for candidate, _, _ in self.failed)
        return done


# ---------------------------------------------------------------------------
# Per-record validation
# ---------------------------------------------------------------------------
def _ref_fields(raw: Any) -> tuple[str | None, str | None]:
    """Best-effort identifiers of a raw record, never echoing arbitrary content."""
    if isinstance(raw, MeasurementInput):
        return str(raw.sensor_id), raw.source_id
    if isinstance(raw, dict):
        sensor_id = raw.get("sensor_id")
        source_id = raw.get("source_id")
        return (
            sensor_id if isinstance(sensor_id, str) and len(sensor_id) <= 64 else None,
            source_id[:128] if isinstance(source_id, str) else None,
        )
    return None, None


def _issue(index: int, raw: Any, code: str, reason: str) -> RecordIssue:
    sensor_id, source_id = _ref_fields(raw)
    return RecordIssue(
        index=index, sensor_id=sensor_id, source_id=source_id, code=code, reason=reason
    )


def _parse_item(index: int, raw: Any) -> tuple[MeasurementInput | None, RecordIssue | None]:
    if isinstance(raw, MeasurementInput):
        return raw, None
    if not isinstance(raw, dict):
        return None, _issue(index, raw, INVALID_RECORD, "El registro debe ser un objeto JSON.")
    try:
        return MeasurementInput.model_validate(raw), None
    except Exception as exc:  # noqa: BLE001 - one bad record must never abort the batch
        errors = getattr(exc, "errors", None)
        if callable(errors):
            parts = [
                f"{'.'.join(str(p) for p in error.get('loc', ())) or 'registro'}: "
                f"{error.get('msg', 'Valor inválido.')}"
                for error in errors()
            ]
            reason = "; ".join(parts)[:500]
        else:
            reason = "Valor no interpretable."
        return None, _issue(index, raw, INVALID_RECORD, reason)


def _catalog_issue(item: MeasurementInput, sensor: Sensor | None) -> tuple[str, str] | None:
    if sensor is None:
        return UNKNOWN_SENSOR, "Sensor inexistente."
    if sensor.status != "active":
        return INACTIVE_SENSOR, "Sensor no activo."
    if item.unit != sensor.unit:
        return UNIT_MISMATCH, f"Unidad incompatible; se esperaba {sensor.unit}."
    return None


def _load_sensors(db: Session, sensor_ids: set[uuid.UUID]) -> dict[uuid.UUID, Sensor]:
    return {
        sensor.id: sensor
        for sensor in db.scalars(select(Sensor).where(Sensor.id.in_(sensor_ids)))
    }


# ---------------------------------------------------------------------------
# Persistence shared by the API path and the spool replay
# ---------------------------------------------------------------------------
def _key_exists(db: Session, key: tuple[uuid.UUID, str]) -> bool:
    return (
        db.scalar(
            select(Measurement.id).where(
                Measurement.sensor_id == key[0], Measurement.source_id == key[1]
            )
        )
        is not None
    )


def persist_records(db: Session, candidates: list[Candidate], outcome: PersistOutcome) -> None:
    """Insert ``candidates`` and commit; fill ``outcome`` with the per-record result.

    ``outcome.accepted`` is filled only after the commit succeeds, so it always
    means "confirmed in PostgreSQL". Connectivity errors propagate (the caller
    decides to spool or retry); errors specific to one record are isolated in a
    savepoint and reported in ``outcome.failed``.
    """
    if not candidates:
        return
    sensor_ids = {candidate.item.sensor_id for candidate in candidates}
    source_ids = {candidate.item.source_id for candidate in candidates}
    stored = {
        (row[0], row[1])
        for row in db.execute(
            select(Measurement.sensor_id, Measurement.source_id).where(
                Measurement.sensor_id.in_(sensor_ids),
                Measurement.source_id.in_(source_ids),
            )
        ).all()
    }
    seen: set[tuple[uuid.UUID, str]] = set()
    staged: list[tuple[Candidate, Measurement]] = []
    for candidate in candidates:
        item = candidate.item
        key = (item.sensor_id, item.source_id)
        if key in stored:
            outcome.duplicates.append(
                (candidate, DUPLICATE_STORED, "Ya existe una medición con ese sensor_id y source_id.")
            )
            continue
        if key in seen:
            outcome.duplicates.append(
                (candidate, DUPLICATE_IN_BATCH, "Repetido dentro del mismo lote; se omite.")
            )
            continue
        seen.add(key)
        measurement = Measurement(
            sensor_id=item.sensor_id,
            observed_at=item.observed_at,
            value=item.value,
            unit=item.unit,
            source_id=item.source_id,
            sequence=item.sequence,
            quality="valid",
        )
        try:
            # Savepoint: a concurrent duplicate cannot abort the whole batch.
            with db.begin_nested():
                db.add(measurement)
                db.flush()
        except IntegrityError:
            if _key_exists(db, key):
                outcome.duplicates.append(
                    (candidate, DUPLICATE_STORED, "Insertada antes por una solicitud concurrente.")
                )
            else:
                outcome.failed.append(
                    (
                        candidate,
                        STORAGE_REJECTED,
                        "PostgreSQL rechazó el registro por una restricción de integridad.",
                    )
                )
            continue
        except DBAPIError as exc:
            if is_database_unavailable(exc):
                raise
            origin = type(exc.orig).__name__ if exc.orig is not None else type(exc).__name__
            outcome.failed.append(
                (candidate, STORAGE_REJECTED, f"PostgreSQL rechazó el registro ({origin}).")
            )
            continue
        staged.append((candidate, measurement))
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
    outcome.accepted.extend(staged)


def _analyze_after_commit(
    db: Session,
    accepted: list[tuple[Candidate, Measurement]],
    settings: Settings,
    mongo_store,
) -> None:
    # Analysis happens only after persistence and commit. A detector failure
    # must not hide the fact that telemetry was stored successfully.
    for _, measurement in accepted:
        try:
            analyze_measurement(db, measurement, settings, mongo_store=mongo_store)
        except Exception:
            logger.exception("Analysis failed for measurement %s", measurement.id)


def _safe_rollback(db: Session) -> None:
    try:
        db.rollback()
    except Exception:  # noqa: BLE001 - the connection may already be gone
        logger.debug("Rollback failed after a database error", exc_info=True)


# ---------------------------------------------------------------------------
# API ingestion
# ---------------------------------------------------------------------------
def ingest_measurements(
    db: Session,
    batch: MeasurementBatch,
    settings: Settings,
    principal: TelemetryPrincipal | None = None,
    mongo_store=None,
    spool: TelemetrySpool | None = None,
) -> BatchResultData:
    rejections: list[RecordIssue] = []
    duplicate_items: list[RecordIssue] = []
    pending_items: list[RecordRef] = []
    unstored_items: list[RecordIssue] = []
    measurement_ids: list[uuid.UUID] = []

    # 1. Structural and security validation, record by record (no database).
    prefix = principal.source_prefix if principal is not None else None
    candidates: list[Candidate] = []
    for index, raw in enumerate(batch.measurements):
        item, issue = _parse_item(index, raw)
        if issue is not None:
            rejections.append(issue)
            continue
        assert item is not None
        if prefix is not None and not item.source_id.startswith(prefix):
            rejections.append(
                _issue(
                    index,
                    item,
                    SOURCE_PREFIX_FORBIDDEN,
                    f"El emisor técnico sólo puede usar source_id con el prefijo '{prefix}'.",
                )
            )
            continue
        candidates.append(Candidate(index=index, item=item))

    unavailable: BaseException | None = None
    accepted: list[tuple[Candidate, Measurement]] = []
    resolved: set[int] = set()

    # 2. Catalog validation (sensor exists / active / unit). Needs PostgreSQL;
    #    if it is down the check is deferred to the replay.
    try:
        sensors = _load_sensors(db, {c.item.sensor_id for c in candidates})
    except Exception as exc:  # noqa: BLE001
        if not is_database_unavailable(exc):
            raise
        _safe_rollback(db)
        unavailable = exc
        sensors = None
    if sensors is not None:
        valid: list[Candidate] = []
        for candidate in candidates:
            problem = _catalog_issue(candidate.item, sensors.get(candidate.item.sensor_id))
            if problem is None:
                candidate.catalog_checked = True
                valid.append(candidate)
            else:
                rejections.append(_issue(candidate.index, candidate.item, *problem))
        candidates = valid

    # 3. Persist (idempotent). Duplicates are skipped and reported.
    if sensors is not None and candidates:
        outcome = PersistOutcome()
        try:
            persist_records(db, candidates, outcome)
        except Exception as exc:  # noqa: BLE001
            if not is_database_unavailable(exc):
                raise
            _safe_rollback(db)
            unavailable = exc
            outcome.accepted.clear()  # nothing was committed
        accepted = outcome.accepted
        resolved = outcome.resolved()
        measurement_ids = [measurement.id for _, measurement in accepted]
        for candidate, code, reason in outcome.duplicates:
            duplicate_items.append(_issue(candidate.index, candidate.item, code, reason))
        for candidate, code, reason in outcome.failed:
            rejections.append(_issue(candidate.index, candidate.item, code, reason))
        if unavailable is None:
            _analyze_after_commit(db, accepted, settings, mongo_store)

    # 4. Valid records PostgreSQL could not confirm go to the spool, never
    #    reported as persisted.
    leftover = [c for c in candidates if c.index not in resolved]
    if leftover and unavailable is not None:
        if spool is None:
            # Spool disabled (or caller without one): keep the historical
            # behaviour and surface the database failure.
            raise unavailable
        # Same (sensor_id, source_id) twice in one batch: keep the first only.
        unique: list[Candidate] = []
        seen_keys: set[tuple[uuid.UUID, str]] = set()
        for candidate in leftover:
            key = (candidate.item.sensor_id, candidate.item.source_id)
            if key in seen_keys:
                duplicate_items.append(
                    _issue(
                        candidate.index,
                        candidate.item,
                        DUPLICATE_IN_BATCH,
                        "Repetido dentro del mismo lote; se omite.",
                    )
                )
                continue
            seen_keys.add(key)
            unique.append(candidate)
        leftover = unique
        entries = [
            SpoolEntry(
                # ``sequence`` is optional; omit it instead of persisting an
                # explicit ``null`` so the replay validates against the same
                # non-nullable input schema as an external client.
                record=candidate.item.model_dump(mode="json", exclude_none=True),
                catalog_checked=candidate.catalog_checked,
            )
            for candidate in leftover
        ]
        for candidate, stored in zip(leftover, spool.append(entries)):
            if stored.stored:
                pending_items.append(
                    RecordRef(
                        index=candidate.index,
                        sensor_id=str(candidate.item.sensor_id),
                        source_id=candidate.item.source_id,
                    )
                )
            else:
                unstored_items.append(
                    _issue(
                        candidate.index,
                        candidate.item,
                        stored.code or SPOOL_DISABLED,
                        stored.reason or "No se pudo conservar el registro.",
                    )
                )
        logger.warning(
            "PostgreSQL no disponible (%s): %d registros pendientes en el spool, %d sin almacenar.",
            type(unavailable).__name__,
            len(pending_items),
            len(unstored_items),
        )

    for bucket in (rejections, duplicate_items, unstored_items):
        bucket.sort(key=lambda entry: entry.index)
    pending_items.sort(key=lambda entry: entry.index)
    return BatchResultData(
        accepted=len(accepted),
        duplicates=len(duplicate_items),
        rejected=len(rejections),
        measurement_ids=measurement_ids,
        pending=len(pending_items),
        not_stored=len(unstored_items),
        rejections=rejections,
        duplicate_items=duplicate_items,
        pending_items=pending_items,
        unstored_items=unstored_items,
    )


# ---------------------------------------------------------------------------
# Spool recovery
# ---------------------------------------------------------------------------
@dataclass
class ReplayReport:
    persisted: int = 0
    duplicates: int = 0
    rejected: int = 0
    failed: int = 0
    corrupt: int = 0
    unreadable_files: int = 0
    remaining: int = 0
    database_unavailable: bool = False
    skipped: bool = False

    @property
    def changed(self) -> bool:
        return bool(
            self.persisted
            or self.duplicates
            or self.rejected
            or self.failed
            or self.corrupt
            or self.unreadable_files
        )


def _entry_summary(entry: SpoolEntry, code: str, reason: str) -> dict[str, Any]:
    record = entry.record
    return {
        "entry_id": entry.entry_id,
        "enqueued_at": entry.enqueued_at,
        "attempts": entry.attempts,
        "code": code,
        "reason": reason,
        "record": record,
    }


def _replay_segment(session_factory, settings: Settings, spool: TelemetrySpool, path, mongo_store, report: ReplayReport) -> bool:
    """Replay one segment. Returns ``False`` when PostgreSQL is unavailable."""
    segment = spool.read_segment(path)
    if segment.error is not None:
        report.unreadable_files += 1
        return True

    corrupt_items = [
        {"segment": path.name, "line": number, "reason": why, "raw": raw.decode("utf-8", "replace")[:2000]}
        for number, raw, why in segment.corrupt
    ]

    candidates: list[Candidate] = []
    for position, entry in enumerate(segment.entries):
        try:
            item = MeasurementInput.model_validate(entry.record)
        except Exception as exc:  # noqa: BLE001 - damaged record, isolate it
            corrupt_items.append(
                {
                    "segment": path.name,
                    "entry_id": entry.entry_id,
                    "reason": f"Registro inválido en el spool: {type(exc).__name__}",
                }
            )
            continue
        candidates.append(
            Candidate(index=position, item=item, catalog_checked=entry.catalog_checked)
        )

    outcome = PersistOutcome()
    catalog_rejected: list[tuple[Candidate, str, str]] = []
    generic_failure: str | None = None
    if candidates:
        db: Session = session_factory()
        try:
            unchecked = [c for c in candidates if not c.catalog_checked]
            if unchecked:
                sensors = _load_sensors(db, {c.item.sensor_id for c in unchecked})
                for candidate in unchecked:
                    problem = _catalog_issue(
                        candidate.item, sensors.get(candidate.item.sensor_id)
                    )
                    if problem is not None:
                        catalog_rejected.append((candidate, *problem))
            rejected_ids = {c.index for c, _, _ in catalog_rejected}
            persist_records(db, [c for c in candidates if c.index not in rejected_ids], outcome)
            _analyze_after_commit(db, outcome.accepted, settings, mongo_store)
        except Exception as exc:  # noqa: BLE001
            _safe_rollback(db)
            if is_database_unavailable(exc):
                report.database_unavailable = True
                return False  # leave the segment untouched
            logger.exception("Replay of spool segment %s failed", path.name)
            generic_failure = f"{type(exc).__name__}"
            outcome.accepted.clear()
        finally:
            db.close()

    # Decide what leaves the spool. Persisted and duplicate records leave only
    # because PostgreSQL confirmed them; the rest are quarantined or retried.
    persisted_ids = {c.index for c, _ in outcome.accepted}
    duplicate_ids = {c.index for c, _, _ in outcome.duplicates}
    reject_map = {c.index: (code, reason) for c, code, reason in catalog_rejected}
    failed_map = {c.index: (code, reason) for c, code, reason in outcome.failed}
    candidate_ids = {c.index for c in candidates}

    remaining: list[SpoolEntry] = []
    rejected_items: list[dict[str, Any]] = []
    failed_items: list[dict[str, Any]] = []
    for position, entry in enumerate(segment.entries):
        if position not in candidate_ids:
            continue  # damaged record already queued for quarantine
        if position in persisted_ids:
            report.persisted += 1
        elif position in duplicate_ids:
            report.duplicates += 1
        elif position in reject_map:
            report.rejected += 1
            rejected_items.append(_entry_summary(entry, *reject_map[position]))
        else:
            code, reason = failed_map.get(
                position, (STORAGE_REJECTED, generic_failure or "Reintento pendiente.")
            )
            entry.attempts += 1
            if entry.attempts >= spool.max_attempts:
                report.failed += 1
                failed_items.append(_entry_summary(entry, code, reason))
            else:
                remaining.append(entry)

    report.corrupt += len(corrupt_items)
    spool.quarantine("corrupt", corrupt_items)
    spool.quarantine("rejected", rejected_items)
    spool.quarantine("failed", failed_items)
    if spool.log_rejected:
        for item in rejected_items + failed_items:
            logger.warning(
                "Registro del spool descartado (%s): %s [entry %s]",
                item["code"],
                item["reason"],
                item["entry_id"],
            )
    for item in corrupt_items:
        logger.error("Registro dañado en el spool (%s): %s", path.name, item["reason"])
    spool.rewrite_segment(path, remaining)
    return True


def replay_spool(
    session_factory, settings: Settings, spool: TelemetrySpool, mongo_store=None
) -> ReplayReport:
    """Try to persist everything pending in the spool, segment by segment.

    A damaged line, an unreadable file or a failing segment never stops the
    others. If PostgreSQL is unavailable the replay stops without touching the
    files. Safe to call at any time and from several callers: only one replay
    runs at once.
    """
    report = ReplayReport()
    if not spool.begin_replay():
        report.skipped = True
        return report
    try:
        for path in spool.pending_segments():
            try:
                if not _replay_segment(session_factory, settings, spool, path, mongo_store, report):
                    break
            except Exception:  # noqa: BLE001 - keep recovering the other segments
                logger.exception("Unexpected failure replaying %s", path.name)
        _, report.remaining, _ = spool.usage()
    finally:
        spool.end_replay()

    if report.database_unavailable:
        if not spool.db_unavailable_logged:
            spool.db_unavailable_logged = True
            logger.warning(
                "Recuperación del spool en pausa: PostgreSQL no disponible (%d registros pendientes).",
                report.remaining,
            )
    else:
        spool.db_unavailable_logged = False
    if report.changed:
        logger.info(
            "Recuperación del spool: %d persistidos, %d duplicados, %d rechazados, %d agotados, "
            "%d dañados, %d archivos ilegibles; quedan %d pendientes.",
            report.persisted,
            report.duplicates,
            report.rejected,
            report.failed,
            report.corrupt,
            report.unreadable_files,
            report.remaining,
        )
    return report


def recover_spool(app) -> ReplayReport | None:
    """Synchronous recovery attempt used at start-up and by the worker."""
    spool: TelemetrySpool | None = getattr(app.state, "telemetry_spool", None)
    if spool is None or not spool.has_pending():
        return None
    return replay_spool(
        app.state.session_factory,
        app.state.settings,
        spool,
        mongo_store=getattr(app.state, "mongo_store", None),
    )


async def spool_worker_loop(app) -> None:
    interval = max(app.state.settings.telemetry_spool_replay_seconds, 0.1)
    while True:
        try:
            await asyncio.to_thread(recover_spool, app)
        except Exception:  # pragma: no cover - keep the loop alive
            logger.exception("Unexpected telemetry spool worker failure")
        await asyncio.sleep(interval)
