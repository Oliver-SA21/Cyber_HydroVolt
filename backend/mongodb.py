"""Optional MongoDB document store for complementary AI context.

MongoDB is **not** a second source of truth. It only stores the variable
context of an anomaly (window statistics and references to relational ids) when
``CHV_MONGODB_URI`` is configured and the optional ``pymongo`` dependency is
installed. If either is missing, the store reports ``enabled = False`` and the
API continues to work with PostgreSQL only.

No connection is attempted at import time. The contract and store logic were
validated against MongoDB 7.0.16 in the test suite; production deployment still
requires configuring the URI, credentials and the optional driver.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from importlib.util import find_spec
from typing import Any

from .config import Settings

logger = logging.getLogger(__name__)


class MongoUnavailable(RuntimeError):
    """Raised when a MongoDB operation is requested but cannot be performed."""


def _iso(value: datetime | None) -> str | None:
    """UTC, fixed microsecond width, ``Z`` suffix.

    The fixed width matters: these strings are indexed and sorted, and
    ``...:00Z`` would sort after ``...:00.500000Z`` even though it is earlier.
    A naive datetime (SQLite in tests) is taken as UTC, as the API does.
    """
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace(
        "+00:00", "Z"
    )


_UUID = "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
_TIMESTAMP = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$"
_NUMBER = ["double", "int", "long", "decimal"]

# Single source of truth for the document written to ``analysis_contexts``.
# ``docs/09_database/mongodb/schema`` and ``init_analysis_contexts.js`` are
# generated from it (``python -m backend.mongodb``) and a test keeps them in sync.
# Only operators supported by MongoDB's ``$jsonSchema`` are used.
ANALYSIS_CONTEXT_JSON_SCHEMA: dict[str, Any] = {
    "bsonType": "object",
    "title": "analysis_contexts v1",
    "description": (
        "Contexto variable de una anomalía. Referencia filas de PostgreSQL por UUID "
        "(en texto) y no duplica telemetría, eventos, alertas ni resultados."
    ),
    "required": [
        "schema_version",
        "anomaly_id",
        "measurement_id",
        "sensor_id",
        "device_id",
        "detector",
        "model_version",
        "score",
        "observed_at",
        "detected_at",
        "value",
        "unit",
        "context",
    ],
    "additionalProperties": False,
    "properties": {
        "_id": {"bsonType": ["objectId", "string"]},
        "schema_version": {"bsonType": ["int", "long"], "enum": [1]},
        "anomaly_id": {"bsonType": "string", "pattern": _UUID},
        "measurement_id": {"bsonType": "string", "pattern": _UUID},
        "sensor_id": {"bsonType": "string", "pattern": _UUID},
        "device_id": {"bsonType": ["string", "null"], "pattern": _UUID},
        "detector": {"bsonType": "string", "minLength": 1, "maxLength": 80},
        "model_version": {"bsonType": ["string", "null"], "maxLength": 40},
        "score": {"bsonType": _NUMBER},
        "observed_at": {"bsonType": "string", "pattern": _TIMESTAMP},
        "detected_at": {"bsonType": "string", "pattern": _TIMESTAMP},
        "value": {"bsonType": _NUMBER},
        "unit": {"bsonType": "string", "minLength": 1, "maxLength": 24},
        "context": {
            "bsonType": "object",
            "required": ["samples", "median", "mad", "threshold"],
            "additionalProperties": False,
            "properties": {
                "samples": {"bsonType": ["int", "long"], "minimum": 0},
                "median": {"bsonType": _NUMBER},
                "mad": {"bsonType": _NUMBER, "minimum": 0},
                "threshold": {"bsonType": _NUMBER},
            },
        },
    },
}

# Index names equal the pymongo defaults, so databases created by earlier
# versions (or by the init script) never raise IndexOptionsConflict.
ANALYSIS_CONTEXT_INDEXES: list[dict[str, Any]] = [
    {"name": "anomaly_id_1", "keys": [("anomaly_id", 1)], "unique": True},
    {
        "name": "sensor_id_1_detected_at_-1",
        "keys": [("sensor_id", 1), ("detected_at", -1)],
        "unique": False,
    },
]

TARGET_VALIDATOR = {"$jsonSchema": ANALYSIS_CONTEXT_JSON_SCHEMA}

# After a failure the store answers immediately for this long instead of
# waiting ``serverSelectionTimeoutMS`` again on every anomaly: the write runs in
# the ingestion path and must not stall it (RNF-26) while MongoDB is down.
FAILURE_COOLDOWN_SECONDS = 30.0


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
        self._retry_after = 0.0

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

    @staticmethod
    def _describe_error(exc: Exception) -> str:
        code = getattr(exc, "code", None)
        details = getattr(exc, "details", None)
        parts = [str(exc)]
        if code is not None:
            parts.append(f"code={code}")
        if details:
            parts.append(f"details={details}")
        if code == 13:
            parts.append(
                "el usuario de MongoDB no tiene permisos para gestionar la colección"
            )
        return "; ".join(parts)

    @staticmethod
    def _existing_options(database, name: str) -> dict[str, Any] | None:
        """Options of an existing collection, or ``None`` if it vanished.

        ``list_collections`` is supported by real pymongo. Reduced test doubles
        (mongomock) raise ``NotImplementedError``; in that case the caller
        treats the options as unknown instead of inventing them.
        """
        try:
            collections = database.list_collections(filter={"name": name})
        except TypeError:  # pymongo too old for the ``filter`` keyword
            collections = database.list_collections()
        for info in collections:
            if info.get("name") == name:
                return dict(info.get("options") or {})
        return None

    @staticmethod
    def _ensure_documents_match(collection, json_schema: dict[str, Any]) -> None:
        """Refuse to change the validator if current documents would violate it.

        The check is a read-only query. Documents are never rewritten: an
        incompatible collection is reported so a person can decide what to do.
        """
        offending = collection.find_one({"$nor": [{"$jsonSchema": json_schema}]})
        if offending is not None:
            raise MongoUnavailable(
                "La colección contiene al menos un documento incompatible con el "
                f"esquema vigente (_id={offending.get('_id')!r}); no se modificó el "
                "validador ni los datos. Revise esos documentos antes de reintentar."
            )

    def _prepare(self, collection) -> None:
        """Create or reconcile the validated collection and its indexes, once.

        Existing collections are inspected. The validator is replaced with
        ``collMod`` only when it differs and every current document satisfies
        the target schema; otherwise the store raises and leaves the collection
        exactly as it was.
        """
        database = collection.database
        name = self._collection_name
        try:
            exists = name in database.list_collection_names()
            if not exists:
                try:
                    database.create_collection(
                        name,
                        validator=TARGET_VALIDATOR,
                        validationLevel="strict",
                        validationAction="error",
                    )
                except Exception as exc:  # another worker may have created it
                    if getattr(exc, "code", None) != 48:  # NamespaceExists
                        raise
            else:
                options = self._existing_options(database, name)
                current = (options or {}).get("validator")
                level = (options or {}).get("validationLevel", "strict")
                action = (options or {}).get("validationAction", "error")
                if options is None or current != TARGET_VALIDATOR or level != "strict" or action != "error":
                    self._ensure_documents_match(
                        collection, ANALYSIS_CONTEXT_JSON_SCHEMA
                    )
                    try:
                        database.command(
                            {
                                "collMod": name,
                                "validator": TARGET_VALIDATOR,
                                "validationLevel": "strict",
                                "validationAction": "error",
                            }
                        )
                    except NotImplementedError:
                        # mongomock and similar doubles do not implement collMod.
                        logger.debug(
                            "El cliente MongoDB de pruebas no implementa collMod; "
                            "no se puede verificar el validador en este entorno."
                        )
        except NotImplementedError:
            # Reduced doubles also lack listCollections/$jsonSchema. Indexes are
            # still created below; this path never runs against real pymongo.
            logger.debug(
                "El cliente MongoDB de pruebas no implementa la inspección de "
                "colecciones; se omite la reconciliación del validador."
            )
        except MongoUnavailable:
            raise
        except Exception as exc:
            message = self._describe_error(exc)
            logger.error("No se pudo preparar la colección %s: %s", name, message)
            raise MongoUnavailable(
                f"No se pudo preparar la colección «{name}» de MongoDB: {message}"
            ) from exc

        self._ensure_indexes(collection)

    def _ensure_indexes(self, collection) -> None:
        for index in ANALYSIS_CONTEXT_INDEXES:
            try:
                collection.create_index(
                    index["keys"], name=index["name"], unique=index["unique"]
                )
            except NotImplementedError:
                logger.debug(
                    "El cliente MongoDB de pruebas no implementa índices; se omite %s.",
                    index["name"],
                )
            except Exception as exc:
                message = self._describe_error(exc)
                logger.error("No se pudo crear el índice %s: %s", index["name"], message)
                raise MongoUnavailable(
                    f"No se pudo crear el índice «{index['name']}»: {message}"
                ) from exc
        self._indexes_ready = True

    def _save_sync(self, document: dict[str, Any]) -> bool:
        if time.monotonic() < self._retry_after:
            raise MongoUnavailable("MongoDB no respondió hace poco; reintento diferido.")
        try:
            collection = self._get_collection()
            if not self._indexes_ready:
                self._prepare(collection)
            collection.replace_one(
                {"anomaly_id": document["anomaly_id"]},
                document,
                upsert=True,
            )
        except Exception:
            # Validation/permission/schema errors are reported to the caller and
            # the cooldown prevents retrying a broken store on every anomaly.
            self._retry_after = time.monotonic() + FAILURE_COOLDOWN_SECONDS
            raise
        self._retry_after = 0.0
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


if __name__ == "__main__":  # pragma: no cover - export helper
    # python -m backend.mongodb  -> prints the validator used by the collection
    print(json.dumps(ANALYSIS_CONTEXT_JSON_SCHEMA, indent=2, ensure_ascii=False))
