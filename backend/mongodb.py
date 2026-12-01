"""Optional MongoDB document store for complementary AI context.

MongoDB is **not** a second source of truth. It only stores the variable
context of an anomaly (window statistics and references to relational ids) when
``CHV_MONGODB_URI`` is configured and the optional ``pymongo`` dependency is
installed. If either is missing, the store reports ``enabled = False`` and the
API continues to work with PostgreSQL only.

No connection is attempted at import time. This module does not claim that
MongoDB integration was validated in the current environment.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from importlib.util import find_spec
from typing import Any

from .config import Settings

logger = logging.getLogger(__name__)


class MongoUnavailable(RuntimeError):
    """Raised when a MongoDB operation is requested but cannot be performed."""


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat().replace("+00:00", "Z")


def build_analysis_document(
    anomaly,
    measurement,
    sensor,
    context: dict[str, Any],
) -> dict[str, Any]:
    """Build a document that references, but does not replace, relational rows."""
    return {
        "schema_version": 1,
        "anomaly_id": str(anomaly.id),
        "measurement_id": str(measurement.id),
        "sensor_id": str(measurement.sensor_id),
        "device_id": str(sensor.device_id) if sensor is not None else None,
        "detector": anomaly.detector,
        "model_version": anomaly.model_version,
        "score": anomaly.score,
        "observed_at": _iso(measurement.observed_at),
        "detected_at": _iso(anomaly.detected_at),
        "value": measurement.value,
        "unit": measurement.unit,
        "context": {
            "samples": int(context.get("samples", 0)),
            "median": float(context.get("median", 0.0)),
            "mad": float(context.get("mad", 0.0)),
            "threshold": float(context.get("threshold", 0.0)),
        },
    }


class MongoDocumentStore:
    """Lazy, optional document store; disabled unless explicitly configured."""

    def __init__(self, settings: Settings) -> None:
        self._uri = settings.mongodb_uri.strip()
        self._database = settings.mongodb_database
        self._collection_name = settings.mongodb_analysis_collection
        self._client = None
        self._indexes_ready = False

    @property
    def driver_available(self) -> bool:
        """Whether the optional ``pymongo`` driver can be imported.

        ``find_spec`` does not import the module, so checking the driver does
        not connect to MongoDB nor slow down start-up.
        """

        return find_spec("pymongo") is not None

    @property
    def enabled(self) -> bool:
        """The store is usable only with both a URI and the optional driver.

        Reporting ``enabled`` without the driver would make every anomaly log a
        warning it cannot avoid. The API still operates with PostgreSQL only.
        """

        return bool(self._uri) and self.driver_available

    def _get_collection(self):
        if not self.enabled:
            raise MongoUnavailable("MongoDB no está configurado.")
        try:
            from pymongo import MongoClient  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - depends on optional install
            raise MongoUnavailable(
                "El controlador pymongo no está instalado; MongoDB permanece deshabilitado."
            ) from exc
        if self._client is None:
            self._client = MongoClient(self._uri, serverSelectionTimeoutMS=2000)
        return self._client[self._database][self._collection_name]

    def _save_sync(self, document: dict[str, Any]) -> bool:
        collection = self._get_collection()
        if not self._indexes_ready:
            collection.create_index("anomaly_id", unique=True)
            collection.create_index([("sensor_id", 1), ("detected_at", -1)])
            self._indexes_ready = True
        collection.replace_one(
            {"anomaly_id": document["anomaly_id"]},
            document,
            upsert=True,
        )
        return True

    async def save_analysis_context(self, document: dict[str, Any]) -> bool:
        if not self.enabled:
            return False
        return await asyncio.to_thread(self._save_sync, document)

    def save_analysis_context_sync(self, document: dict[str, Any]) -> bool:
        """Best-effort synchronous write used from the sync analysis service."""
        if not self.enabled:
            return False
        return self._save_sync(document)

    async def ping(self) -> bool:
        if not self.enabled:
            return False

        def _ping() -> bool:
            self._get_collection().database.command("ping")
            return True

        return await asyncio.to_thread(_ping)

    async def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
