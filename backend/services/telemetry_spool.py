"""Local durable spool (JSONL) for telemetry that PostgreSQL has not confirmed.

This module only deals with files. It knows nothing about SQLAlchemy and it is
**not** a database: PostgreSQL stays the single source of truth. The spool holds
records that were validated but could not be persisted because PostgreSQL was
unavailable. A record leaves the spool only after the caller confirms that it
was persisted (or that it is a duplicate of an already persisted one), or after
it is moved to the quarantine directory with its reason.

The transactional outbox is a different mechanism (events derived from
operations already committed) and is not touched by this module.

Layout under ``CHV_TELEMETRY_SPOOL_DIR``::

    pending-<utc timestamp>-<id>.jsonl   one segment per accepted append call
    quarantine/rejected-YYYYMMDD.jsonl   records refused at replay (with reason)
    quarantine/failed-YYYYMMDD.jsonl     records that exhausted their attempts
    quarantine/corrupt-YYYYMMDD.jsonl    damaged lines (raw text preserved)

Every pending line is a JSON object ``{"v", "id", "at", "attempts",
"catalog_checked", "record", "sha256"}``. ``sha256`` covers the canonical JSON
of ``record`` so that truncated or edited lines are detected on replay.

Concurrency: a process-wide lock serialises file operations and a separate
non-blocking lock keeps a single replay running. The spool assumes a single API
process per spool directory.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

from ..config import Settings

logger = logging.getLogger(__name__)

SPOOL_FORMAT_VERSION = 1
SEGMENT_PREFIX = "pending-"
SEGMENT_SUFFIX = ".jsonl"
QUARANTINE_DIRNAME = "quarantine"

# Failure codes reported to the caller for records that could not be stored.
SPOOL_FULL = "SPOOL_FULL"
SPOOL_UNAVAILABLE = "SPOOL_UNAVAILABLE"
SPOOL_DISABLED = "SPOOL_DISABLED"

_REQUIRED_KEYS = ("v", "id", "at", "attempts", "catalog_checked", "record", "sha256")


def _canonical(record: dict[str, Any]) -> str:
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(record: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest()


@dataclass
class SpoolEntry:
    """One pending telemetry record."""

    record: dict[str, Any]
    catalog_checked: bool = True
    attempts: int = 0
    entry_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    enqueued_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    )

    def to_line(self) -> str:
        payload = {
            "v": SPOOL_FORMAT_VERSION,
            "id": self.entry_id,
            "at": self.enqueued_at,
            "attempts": self.attempts,
            "catalog_checked": self.catalog_checked,
            "record": self.record,
            "sha256": _digest(self.record),
        }
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n"

    @classmethod
    def from_line(cls, raw: bytes) -> "SpoolEntry":
        """Parse and verify one line; raises ``ValueError`` when it is damaged."""
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"JSON ilegible: {type(exc).__name__}") from exc
        if not isinstance(payload, dict):
            raise ValueError("La línea no es un objeto JSON.")
        missing = [key for key in _REQUIRED_KEYS if key not in payload]
        if missing:
            raise ValueError(f"Faltan campos: {', '.join(missing)}")
        if payload["v"] != SPOOL_FORMAT_VERSION:
            raise ValueError(f"Versión de formato no soportada: {payload['v']!r}")
        record = payload["record"]
        if not isinstance(record, dict):
            raise ValueError("El campo 'record' no es un objeto.")
        if payload["sha256"] != _digest(record):
            raise ValueError("La suma de verificación no coincide.")
        attempts = payload["attempts"]
        if not isinstance(attempts, int) or isinstance(attempts, bool) or attempts < 0:
            raise ValueError("Contador de intentos inválido.")
        return cls(
            record=record,
            catalog_checked=bool(payload["catalog_checked"]),
            attempts=attempts,
            entry_id=str(payload["id"]),
            enqueued_at=str(payload["at"]),
        )


@dataclass
class AppendOutcome:
    """Result for one entry passed to :meth:`TelemetrySpool.append`."""

    stored: bool
    code: str | None = None
    reason: str | None = None


@dataclass
class SegmentRead:
    path: Path
    entries: list[SpoolEntry] = field(default_factory=list)
    corrupt: list[tuple[int, bytes, str]] = field(default_factory=list)  # (line, raw, why)
    error: str | None = None  # the whole file could not be read


class TelemetrySpool:
    """Append/rewrite operations over the pending segments."""

    def __init__(
        self,
        directory: str | os.PathLike[str],
        *,
        max_bytes: int,
        max_records: int,
        min_free_bytes: int,
        max_attempts: int = 10,
        log_rejected: bool = True,
    ) -> None:
        self.directory = Path(directory)
        self.max_bytes = max_bytes
        self.max_records = max_records
        self.min_free_bytes = min_free_bytes
        self.max_attempts = max_attempts
        self.log_rejected = log_rejected
        # Quarantine is bounded too; it never competes with pending capacity.
        self.quarantine_max_bytes = max(1024 * 1024, max_bytes // 10)
        self._lock = threading.RLock()
        self._replay_lock = threading.Lock()
        self._count_cache: dict[str, tuple[int, int, int]] = {}
        self._limit_reached = False
        self._last_error: str | None = None
        self._reported_bad_files: set[tuple[str, int, int]] = set()
        self.db_unavailable_logged = False

    # ------------------------------------------------------------------ setup
    @classmethod
    def from_settings(cls, settings: Settings) -> "TelemetrySpool":
        return cls(
            settings.telemetry_spool_dir,
            max_bytes=settings.telemetry_spool_max_bytes,
            max_records=settings.telemetry_spool_max_records,
            min_free_bytes=settings.telemetry_spool_min_free_bytes,
            max_attempts=settings.telemetry_spool_max_attempts,
            log_rejected=settings.telemetry_spool_log_rejected,
        )

    @property
    def quarantine_dir(self) -> Path:
        return self.directory / QUARANTINE_DIRNAME

    def startup_cleanup(self) -> None:
        """Remove ``.tmp`` leftovers of an interrupted rewrite (originals are intact)."""
        try:
            for leftover in self.directory.glob(f"{SEGMENT_PREFIX}*.tmp"):
                try:
                    leftover.unlink()
                except OSError:
                    logger.warning("No se pudo eliminar el temporal del spool %s", leftover.name)
        except OSError as exc:
            logger.warning("No se pudo examinar el directorio del spool: %s", exc)

    # -------------------------------------------------------------- inspection
    def pending_segments(self) -> list[Path]:
        try:
            return sorted(
                path
                for path in self.directory.iterdir()
                if path.is_file()
                and path.name.startswith(SEGMENT_PREFIX)
                and path.name.endswith(SEGMENT_SUFFIX)
            )
        except FileNotFoundError:
            return []
        except OSError as exc:
            self._last_error = f"{type(exc).__name__}: {exc}"
            return []

    def has_pending(self) -> bool:
        return bool(self.pending_segments())

    def _segment_records(self, path: Path) -> tuple[int, int]:
        """Return ``(bytes, lines)`` for a segment, using a size/mtime cache."""
        try:
            info = path.stat()
        except OSError:
            return 0, 0
        cached = self._count_cache.get(path.name)
        if cached and cached[0] == info.st_size and cached[1] == info.st_mtime_ns:
            return info.st_size, cached[2]
        try:
            with path.open("rb") as handle:
                lines = sum(1 for chunk in handle if chunk.strip())
        except OSError:
            lines = 0
        self._count_cache[path.name] = (info.st_size, info.st_mtime_ns, lines)
        return info.st_size, lines

    def usage(self) -> tuple[int, int, int]:
        """Return ``(pending_bytes, pending_records, segments)``."""
        total_bytes = total_records = 0
        segments = self.pending_segments()
        for path in segments:
            size, lines = self._segment_records(path)
            total_bytes += size
            total_records += lines
        return total_bytes, total_records, len(segments)

    def _quarantine_bytes(self) -> int:
        try:
            return sum(p.stat().st_size for p in self.quarantine_dir.iterdir() if p.is_file())
        except OSError:
            return 0

    def stats(self) -> dict[str, Any]:
        with self._lock:
            pending_bytes, pending_records, segments = self.usage()
            return {
                "directory": str(self.directory),
                "pending_records": pending_records,
                "pending_bytes": pending_bytes,
                "segments": segments,
                "quarantine_bytes": self._quarantine_bytes(),
                "max_bytes": self.max_bytes,
                "max_records": self.max_records,
                "limit_reached": self._limit_reached,
                "last_error": self._last_error,
            }

    # ------------------------------------------------------------------ append
    def append(self, entries: Sequence[SpoolEntry]) -> list[AppendOutcome]:
        """Persist ``entries`` to a new segment, one independent outcome each.

        A record is reported as stored only after its line was written; the
        segment is flushed and ``fsync``-ed before returning. A failure on one
        record (limit, I/O error) never prevents the others from being stored.
        """
        outcomes = [AppendOutcome(False, SPOOL_UNAVAILABLE, "No procesado.") for _ in entries]
        if not entries:
            return outcomes
        with self._lock:
            try:
                self.directory.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
                segment = self.directory / (
                    f"{SEGMENT_PREFIX}{stamp}-{uuid.uuid4().hex[:8]}{SEGMENT_SUFFIX}"
                )
                handle = segment.open("ab")
            except OSError as exc:
                return self._fail_all(outcomes, SPOOL_UNAVAILABLE, exc)

            try:
                used_bytes, used_records, _ = self.usage()
                try:
                    free = shutil.disk_usage(self.directory).free
                except OSError:
                    free = None
                written_bytes = 0
                good_offset = 0
                stored_count = 0
                for position, entry in enumerate(entries):
                    try:
                        line = entry.to_line().encode("utf-8")
                    except Exception as exc:  # noqa: BLE001 - isolate this record only
                        outcomes[position] = AppendOutcome(
                            False, SPOOL_UNAVAILABLE, f"Registro no serializable: {type(exc).__name__}"
                        )
                        continue
                    size = len(line)
                    if used_bytes + written_bytes + size > self.max_bytes:
                        outcomes[position] = AppendOutcome(
                            False, SPOOL_FULL, "Se alcanzó el límite de bytes del spool."
                        )
                        continue
                    if used_records + stored_count + 1 > self.max_records:
                        outcomes[position] = AppendOutcome(
                            False, SPOOL_FULL, "Se alcanzó el límite de registros del spool."
                        )
                        continue
                    if free is not None and free - written_bytes - size < self.min_free_bytes:
                        outcomes[position] = AppendOutcome(
                            False, SPOOL_FULL, "Espacio libre en disco por debajo del mínimo."
                        )
                        continue
                    try:
                        handle.write(line)
                        handle.flush()
                    except Exception as exc:  # noqa: BLE001 - OSError and friends, per record
                        self._discard_partial(handle, good_offset)
                        outcomes[position] = AppendOutcome(
                            False, SPOOL_UNAVAILABLE, f"Error de escritura: {type(exc).__name__}"
                        )
                        self._last_error = f"{type(exc).__name__}: {exc}"
                        continue
                    good_offset += size
                    written_bytes += size
                    outcomes[position] = AppendOutcome(True)
                    stored_count += 1
                if stored_count:
                    try:
                        os.fsync(handle.fileno())
                    except OSError as exc:
                        # Durability unknown: do not claim the records are safe.
                        self._last_error = f"{type(exc).__name__}: {exc}"
                        for position, outcome in enumerate(outcomes):
                            if outcome.stored:
                                outcomes[position] = AppendOutcome(
                                    False, SPOOL_UNAVAILABLE, "No se pudo sincronizar el disco."
                                )
            finally:
                handle.close()

            if not any(outcome.stored for outcome in outcomes):
                try:
                    segment.unlink()
                except OSError:
                    pass
            self._note_limits(outcomes)
            return outcomes

    def _discard_partial(self, handle, good_offset: int) -> None:
        """Drop a half-written line so the segment keeps only whole lines."""
        try:
            handle.flush()
        except OSError:
            pass
        try:
            handle.truncate(good_offset)
            handle.seek(good_offset)
        except OSError:
            # A damaged tail line is detected and quarantined on replay.
            pass

    def _fail_all(
        self, outcomes: list[AppendOutcome], code: str, exc: BaseException
    ) -> list[AppendOutcome]:
        self._last_error = f"{type(exc).__name__}: {exc}"
        logger.error(
            "Spool de telemetría no disponible (%s): %s. Los registros no se conservaron.",
            self.directory,
            self._last_error,
        )
        return [
            AppendOutcome(False, code, f"Directorio del spool no utilizable: {type(exc).__name__}")
            for _ in outcomes
        ]

    def _note_limits(self, outcomes: Iterable[AppendOutcome]) -> None:
        full = [o for o in outcomes if o.code == SPOOL_FULL]
        if full:
            if not self._limit_reached:
                self._limit_reached = True
                logger.error(
                    "Spool de telemetría lleno (%s): %s Se rechazan registros nuevos hasta "
                    "que PostgreSQL vuelva y el spool se vacíe.",
                    self.directory,
                    full[0].reason,
                )
            else:
                logger.warning("Spool de telemetría lleno: %d registros no almacenados.", len(full))
        elif self._limit_reached:
            used_bytes, used_records, _ = self.usage()
            if used_bytes < self.max_bytes and used_records < self.max_records:
                self._limit_reached = False

    # ------------------------------------------------------------------ replay
    def begin_replay(self) -> bool:
        """Claim the single replay slot; ``False`` if another replay is running."""
        return self._replay_lock.acquire(blocking=False)

    def end_replay(self) -> None:
        try:
            self._replay_lock.release()
        except RuntimeError:  # pragma: no cover - defensive
            pass

    def read_segment(self, path: Path) -> SegmentRead:
        """Read a segment tolerating damaged lines; never raises."""
        result = SegmentRead(path=path)
        try:
            with self._lock, path.open("rb") as handle:
                data = handle.read()
        except OSError as exc:
            result.error = f"{type(exc).__name__}: {exc}"
            try:
                info = path.stat()
                marker = (path.name, info.st_size, info.st_mtime_ns)
            except OSError:
                marker = (path.name, 0, 0)
            if marker not in self._reported_bad_files:
                self._reported_bad_files.add(marker)
                logger.error("Segmento del spool ilegible (%s): %s", path.name, result.error)
            self._last_error = result.error
            return result
        for number, raw in enumerate(data.split(b"\n"), start=1):
            if not raw.strip():
                continue
            try:
                result.entries.append(SpoolEntry.from_line(raw))
            except ValueError as exc:
                result.corrupt.append((number, raw, str(exc)))
        return result

    def rewrite_segment(self, path: Path, remaining: Sequence[SpoolEntry]) -> None:
        """Replace ``path`` with ``remaining`` atomically, or delete it if empty.

        Only call this after the removed records were confirmed persisted (or
        moved to quarantine). If the process dies before it finishes, the old
        segment stays intact and replay finds the records as duplicates.
        """
        with self._lock:
            if not remaining:
                path.unlink(missing_ok=True)
                self._count_cache.pop(path.name, None)
                return
            temporary = path.with_name(path.name + ".tmp")
            with temporary.open("wb") as handle:
                for entry in remaining:
                    handle.write(entry.to_line().encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
            self._count_cache.pop(path.name, None)

    # -------------------------------------------------------------- quarantine
    def quarantine(self, kind: str, items: Sequence[dict[str, Any]]) -> int:
        """Append diagnostic lines to ``quarantine/<kind>-YYYYMMDD.jsonl``.

        Returns how many were written. When the quarantine cap is reached the
        items are only logged (ids and reasons, never record contents).
        """
        if not items:
            return 0
        written = 0
        with self._lock:
            try:
                self.quarantine_dir.mkdir(parents=True, exist_ok=True)
                target = self.quarantine_dir / (
                    f"{kind}-{datetime.now(timezone.utc):%Y%m%d}{SEGMENT_SUFFIX}"
                )
                used = self._quarantine_bytes()
                with target.open("ab") as handle:
                    for item in items:
                        line = (json.dumps(item, ensure_ascii=False) + "\n").encode("utf-8")
                        if used + len(line) > self.quarantine_max_bytes:
                            break
                        handle.write(line)
                        used += len(line)
                        written += 1
                    handle.flush()
                    os.fsync(handle.fileno())
            except OSError as exc:
                logger.error("No se pudo escribir en la cuarentena del spool: %s", exc)
        dropped = len(items) - written
        if dropped:
            logger.error(
                "Cuarentena del spool llena o no escribible: %d elementos '%s' solo en el log.",
                dropped,
                kind,
            )
        return written
