"""MongoDB document contract: schema, examples, indexes and store behaviour.

No MongoDB server is needed and none is contacted. Two kinds of checks:

* the ``$jsonSchema`` validator is translated to standard JSON Schema and applied
  to the documents the backend really builds and to the example files. This
  validates the *contract*; it does NOT prove how a MongoDB server enforces it;
* ``MongoDocumentStore`` is exercised with ``mongomock`` (an in-memory imitation of
  pymongo). It proves the store's own logic, not compatibility with a real server.

Requires: pip install -r backend/requirements-dbtests.txt
"""

from __future__ import annotations

import copy
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

jsonschema = pytest.importorskip("jsonschema")
mongomock = pytest.importorskip("mongomock")

from backend import mongodb  # noqa: E402
from backend.config import Settings  # noqa: E402
from backend.mongodb import (  # noqa: E402
    ANALYSIS_CONTEXT_INDEXES,
    ANALYSIS_CONTEXT_JSON_SCHEMA,
    MongoDocumentStore,
    MongoUnavailable,
    build_analysis_document,
)

MONGO_DOCS = Path(__file__).resolve().parents[2] / "docs" / "09_database" / "mongodb"
_TYPES = {
    "string": "string", "object": "object", "null": "null", "objectId": "string",
    "double": "number", "decimal": "number", "int": "integer", "long": "integer",
}


def _to_json_schema(node):
    """MongoDB $jsonSchema subset -> JSON Schema draft 2020-12."""
    if isinstance(node, list):
        return [_to_json_schema(item) for item in node]
    if not isinstance(node, dict):
        return node
    out = {}
    for key, value in node.items():
        if key == "bsonType":
            kinds = value if isinstance(value, list) else [value]
            mapped = sorted({_TYPES[kind] for kind in kinds})
            if "integer" in mapped and "number" in mapped:
                mapped.remove("integer")
            out["type"] = mapped if len(mapped) > 1 else mapped[0]
        elif key == "properties":
            out[key] = {name: _to_json_schema(child) for name, child in value.items()}
        else:
            out[key] = value
    return out


VALIDATOR = jsonschema.Draft202012Validator(_to_json_schema(ANALYSIS_CONTEXT_JSON_SCHEMA))


def _errors(document):
    return [e.message for e in VALIDATOR.iter_errors(document)]


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _built(**overrides):
    sensor_id, device_id = "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d", "9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d"
    anomaly = SimpleNamespace(
        id="0f0e8f6a-6a0f-4a4f-9f0e-2f6a0f4a4f9f", detector="robust_zscore", model_version="1",
        score=4.75, detected_at=overrides.get("detected_at", datetime(2026, 12, 1, 10, 15, 2, tzinfo=timezone.utc)),
    )
    measurement = SimpleNamespace(
        id="5b6c7d8e-9f01-4a2b-8c3d-4e5f60718293", sensor_id=sensor_id,
        observed_at=overrides.get("observed_at", datetime(2026, 12, 1, 10, 15, tzinfo=timezone.utc)),
        value=63.4, unit="m3/s",
    )
    return build_analysis_document(
        anomaly, measurement, SimpleNamespace(device_id=device_id),
        {"samples": 30, "median": 45.2, "mad": 2.8, "threshold": 3.5},
    )


# ----------------------------------------------------------------- the contract
def test_documents_built_by_the_backend_satisfy_the_schema():
    assert _errors(_built()) == []


def test_naive_and_fractional_timestamps_are_normalised_to_utc_microseconds():
    document = _built(
        observed_at=datetime(2026, 12, 1, 10, 15, 0),  # naive: SQLite in tests
        detected_at=datetime(2026, 12, 1, 12, 15, 2, 500, tzinfo=timezone(timedelta(hours=2))),
    )
    assert document["observed_at"] == "2026-12-01T10:15:00.000000Z"
    assert document["detected_at"] == "2026-12-01T10:15:02.000500Z"
    assert _errors(document) == []


def test_string_timestamps_sort_chronologically():
    base = datetime(2026, 12, 1, 10, 15, 0, tzinfo=timezone.utc)
    moments = [base + timedelta(microseconds=n) for n in (0, 500_000, 999_999)] + [base + timedelta(seconds=1)]
    rendered = [mongodb._iso(moment) for moment in moments]
    assert rendered == sorted(rendered)


def test_valid_examples_pass():
    for path in [MONGO_DOCS / "analisis_contexto.json", *(MONGO_DOCS / "ejemplos").glob("*.json")]:
        assert _errors(_load(path)) == [], path.name


def test_the_main_example_is_exactly_what_the_backend_builds():
    assert _load(MONGO_DOCS / "analisis_contexto.json") == _built()


@pytest.mark.parametrize("path", sorted((MONGO_DOCS / "ejemplos" / "invalidos").glob("*.json")), ids=lambda p: p.name)
def test_invalid_examples_are_rejected(path):
    assert _errors(_load(path)), f"{path.name} debería ser inválido"


def test_every_required_field_is_enforced():
    good = _built()
    for field in ANALYSIS_CONTEXT_JSON_SCHEMA["required"]:
        broken = copy.deepcopy(good)
        del broken[field]
        assert _errors(broken), field


# ----------------------------------------------------- generated files stay in sync
def test_schema_file_matches_the_code():
    assert _load(MONGO_DOCS / "schema" / "analysis_contexts.schema.json") == ANALYSIS_CONTEXT_JSON_SCHEMA


def test_init_script_embeds_the_same_validator_and_index_names():
    script = (MONGO_DOCS / "init_analysis_contexts.js").read_text(encoding="utf-8")
    embedded = json.dumps(ANALYSIS_CONTEXT_JSON_SCHEMA, indent=2, ensure_ascii=False).replace("\n", "\n  ")
    assert embedded in script
    for index in ANALYSIS_CONTEXT_INDEXES:
        assert f'name: "{index["name"]}"' in script
    assert "password" not in script.lower() and "mongodb://" not in script


def test_index_names_are_the_pymongo_defaults():
    for index in ANALYSIS_CONTEXT_INDEXES:
        default = "_".join(f"{key}_{direction}" for key, direction in index["keys"])
        assert index["name"] == default


def test_no_other_collection_is_defined():
    assert Settings().mongodb_analysis_collection == "analysis_contexts"
    assert not list(MONGO_DOCS.glob("*.js")) or [p.name for p in MONGO_DOCS.glob("*.js")] == ["init_analysis_contexts.js"]


# ------------------------------------------------------------- store (mongomock)
@pytest.fixture()
def created_with(monkeypatch):
    """mongomock cannot create collections with validator options, so it is told to
    accept and record them. Whether a real server enforces them is NOT tested here."""
    from mongomock.database import Database

    recorded: dict = {}
    original = Database.create_collection

    def create_collection(self, name, **kwargs):
        recorded.update(kwargs)
        return original(self, name)

    monkeypatch.setattr(Database, "create_collection", create_collection)
    return recorded


def _store():
    store = MongoDocumentStore(Settings(mongodb_uri="mongodb://example.invalid:27017"))
    store._client = mongomock.MongoClient()
    return store


def test_save_creates_indexes_and_is_idempotent_by_anomaly_id(created_with):
    store = _store()
    document = _built()
    assert store.save_analysis_context_sync(document) is True
    assert store.save_analysis_context_sync({**document, "score": 5.0}) is True  # retry/replay
    collection = store._client[store._database][store._collection_name]
    assert collection.count_documents({}) == 1
    assert collection.find_one({"anomaly_id": document["anomaly_id"]})["score"] == 5.0
    info = collection.index_information()
    assert info["anomaly_id_1"].get("unique") is True
    assert "sensor_id_1_detected_at_-1" in info


def test_the_collection_is_created_with_the_validator(created_with):
    _store().save_analysis_context_sync(_built())
    assert created_with["validator"] == {"$jsonSchema": ANALYSIS_CONTEXT_JSON_SCHEMA}
    assert created_with["validationAction"] == "error" and created_with["validationLevel"] == "strict"


def test_an_existing_collection_without_validator_gets_the_target_validator(tmp_path):
    database, collection = _fake_database()
    store = MongoDocumentStore(Settings(mongodb_uri="mongodb://example.invalid:27017"))
    store._prepare(collection)
    assert [command.get("collMod") for command in database.commands] == [store._collection_name]
    applied = database.commands[0]
    assert applied["validator"] == {"$jsonSchema": ANALYSIS_CONTEXT_JSON_SCHEMA}
    assert applied["validationLevel"] == "strict"
    assert applied["validationAction"] == "error"
    assert collection.indexes


def test_an_existing_collection_with_incompatible_documents_is_not_altered():
    broken = _built()
    broken["anomaly_id"] = "no-es-un-uuid"
    database, collection = _fake_database(documents=[broken])
    store = MongoDocumentStore(Settings(mongodb_uri="mongodb://example.invalid:27017"))

    with pytest.raises(MongoUnavailable, match="documento incompatible"):
        store._prepare(collection)

    assert database.commands == []
    assert collection.documents == [broken]
    assert collection.indexes == []


def test_an_existing_collection_with_the_target_validator_is_not_modified():
    options = {
        "validator": {"$jsonSchema": ANALYSIS_CONTEXT_JSON_SCHEMA},
        "validationLevel": "strict",
        "validationAction": "error",
    }
    database, collection = _fake_database(options=options)
    store = MongoDocumentStore(Settings(mongodb_uri="mongodb://example.invalid:27017"))
    store._prepare(collection)
    assert database.commands == []
    assert collection.indexes


def test_permission_errors_are_reported_with_the_mongo_code():
    class Denied(Exception):
        code = 13
        details = {"errmsg": "not authorized on chv to execute command collMod"}

    database, collection = _fake_database(options={"validator": {"old": True}})
    database.denied = Denied("not authorized")

    store = MongoDocumentStore(Settings(mongodb_uri="mongodb://example.invalid:27017"))
    with pytest.raises(MongoUnavailable, match="permisos"):
        store._prepare(collection)
    assert collection.indexes == []


def test_disabled_store_never_writes():
    store = MongoDocumentStore(Settings(mongodb_uri=""))
    assert store.enabled is False and store.save_analysis_context_sync(_built()) is False


def test_after_a_failure_the_store_fails_fast_then_recovers(created_with, monkeypatch):
    store = _store()
    calls = {"n": 0}
    healthy = store._get_collection

    def broken():
        calls["n"] += 1
        raise RuntimeError("servidor caído")

    monkeypatch.setattr(store, "_get_collection", broken)
    with pytest.raises(RuntimeError):
        store.save_analysis_context_sync(_built())
    started = time.perf_counter()
    for _ in range(5):
        with pytest.raises(MongoUnavailable):
            store.save_analysis_context_sync(_built())
    assert time.perf_counter() - started < 0.2
    assert calls["n"] == 1  # the driver was not asked again during the cooldown

    store._retry_after = 0.0  # cooldown elapsed
    monkeypatch.setattr(store, "_get_collection", healthy)
    assert store.save_analysis_context_sync(_built()) is True


# ------------------------------------------------- test doubles for _prepare
class _FakeDatabase:
    """Minimal database double: no server, but real JSON Schema semantics."""

    def __init__(self, documents, options, denied=None):
        self.documents = documents
        self.options = dict(options)
        self.denied = denied
        self.commands: list[dict] = []
        self.created: dict | None = None
        self.names = {"analysis_contexts"} if options is not None else set()

    def list_collection_names(self):
        return sorted(self.names)

    def list_collections(self, filter=None):  # noqa: A002 - pymongo signature
        return [
            {"name": name, "options": dict(self.options)} for name in sorted(self.names)
        ]

    def create_collection(self, name, **kwargs):
        self.created = kwargs
        self.names.add(name)
        self.options = {
            "validator": kwargs.get("validator"),
            "validationLevel": kwargs.get("validationLevel"),
            "validationAction": kwargs.get("validationAction"),
        }

    def command(self, command):
        self.commands.append(command)
        if self.denied is not None:
            raise self.denied
        if "collMod" in command:
            self.options = {
                "validator": command.get("validator"),
                "validationLevel": command.get("validationLevel"),
                "validationAction": command.get("validationAction"),
            }
            return {"ok": 1.0}
        raise NotImplementedError(command)


class _FakeCollection:
    def __init__(self, database, documents):
        self.database = database
        self.documents = list(documents)
        self.indexes: list[tuple] = []

    def find_one(self, query):
        # Only the compatibility query is used by the store: $nor + $jsonSchema.
        assert query == {"$nor": [{"$jsonSchema": ANALYSIS_CONTEXT_JSON_SCHEMA}]}
        for document in self.documents:
            if not VALIDATOR.is_valid(document):
                return document
        return None

    def create_index(self, keys, name=None, unique=False):
        self.indexes.append((keys, name, unique))
        return name


def _fake_database(documents=None, options=None):
    database = _FakeDatabase(documents or [], options or {})
    return database, _FakeCollection(database, documents or [])


def _store_without_server():
    return MongoDocumentStore(Settings(mongodb_uri="mongodb://example.invalid:27017"))


def test_a_missing_collection_is_created_with_the_validator_and_indexes():
    database, collection = _fake_database()
    database.names.clear()
    _store_without_server()._prepare(collection)
    assert database.created["validator"] == {"$jsonSchema": ANALYSIS_CONTEXT_JSON_SCHEMA}
    assert database.created["validationLevel"] == "strict"
    assert {name for _, name, _ in collection.indexes} == {
        index["name"] for index in ANALYSIS_CONTEXT_INDEXES
    }


# ------------------------------------- document generated by the real service
def test_document_generated_by_the_analysis_service_matches_the_contract():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from backend.database import Base
    from backend.models import Device, Measurement, Sensor
    from backend.services.analysis import analyze_measurement

    engine = create_engine("sqlite+pysqlite://")
    Base.metadata.create_all(engine)

    captured: list[dict] = []

    class CapturingStore:
        enabled = True

        def save_analysis_context_sync(self, document):
            captured.append(document)
            return True

    with Session(engine, expire_on_commit=False) as session:
        device = Device(code="DEV-REAL-1", name="Turbina de prueba")
        session.add(device)
        session.flush()
        sensor = Sensor(
            device_id=device.id,
            code="FLOW-REAL-1",
            name="Caudal",
            measurement_type="flow",
            unit="m3/s",
        )
        session.add(sensor)
        session.flush()

        from datetime import datetime, timedelta, timezone

        start = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
        readings = []
        for index, value in enumerate([45.0, 45.4, 44.8, 45.1, 45.3, 44.9, 45.2, 90.0]):
            row = Measurement(
                sensor_id=sensor.id,
                observed_at=start + timedelta(seconds=index),
                value=value,
                unit="m3/s",
                source_id=f"flow:real:{index}",
            )
            session.add(row)
            readings.append(row)
        session.flush()

        settings = Settings(database_url="sqlite+pysqlite://")
        anomaly, alert = analyze_measurement(
            session, readings[-1], settings, mongo_store=CapturingStore()
        )

        assert anomaly is not None and alert is not None
        assert len(captured) == 1
        document = captured[0]
        assert _errors(document) == []
        assert document["anomaly_id"] == str(anomaly.id)
        assert document["detected_at"].endswith("Z")
        assert document["observed_at"].endswith("Z")
        assert document["context"]["samples"] == 7
