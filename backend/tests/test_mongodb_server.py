"""Integration tests against a REAL MongoDB server (optional).

They are skipped unless ``CHV_TEST_MONGODB_URI`` points to a server where the
user may create and drop the throw-away database ``chv_test_<random>``. No
credential is stored in the repository.

These tests are the ones that prove the ``$jsonSchema`` validator, ``collMod``
and the index reconciliation against MongoDB itself. The mongomock-based tests
in ``test_mongodb_documents.py`` only prove the store's own logic.
"""

from __future__ import annotations

import os
import uuid

import pytest

pymongo = pytest.importorskip("pymongo")

from backend.config import Settings  # noqa: E402
from backend.mongodb import (  # noqa: E402
    ANALYSIS_CONTEXT_INDEXES,
    ANALYSIS_CONTEXT_JSON_SCHEMA,
    MongoDocumentStore,
    MongoUnavailable,
    build_analysis_document,
)
from types import SimpleNamespace  # noqa: E402
from datetime import datetime, timezone  # noqa: E402

URI = os.environ.get("CHV_TEST_MONGODB_URI", "")
pytestmark = pytest.mark.skipif(
    not URI, reason="CHV_TEST_MONGODB_URI no está definida"
)
COLLECTION = "analysis_contexts"


@pytest.fixture()
def database():
    client = pymongo.MongoClient(URI, serverSelectionTimeoutMS=3000)
    name = f"chv_test_{uuid.uuid4().hex[:12]}"
    yield client, client[name]
    client.drop_database(name)
    client.close()


def _document(**overrides):
    anomaly = SimpleNamespace(
        id="0f0e8f6a-6a0f-4a4f-9f0e-2f6a0f4a4f9f",
        detector="robust_zscore",
        model_version="1",
        score=4.75,
        detected_at=datetime(2026, 12, 1, 10, 15, 2, tzinfo=timezone.utc),
    )
    measurement = SimpleNamespace(
        id="5b6c7d8e-9f01-4a2b-8c3d-4e5f60718293",
        sensor_id="1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
        observed_at=datetime(2026, 12, 1, 10, 15, tzinfo=timezone.utc),
        value=63.4,
        unit="m3/s",
    )
    document = build_analysis_document(
        anomaly,
        measurement,
        SimpleNamespace(device_id="9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d"),
        {"samples": 30, "median": 45.2, "mad": 2.8, "threshold": 3.5},
    )
    document.update(overrides)
    return document


def _store(database_name: str) -> MongoDocumentStore:
    return MongoDocumentStore(
        Settings(mongodb_uri=URI, mongodb_database=database_name)
    )


def _options(database) -> dict:
    info = next(
        database.list_collections(filter={"name": COLLECTION}), None
    )
    assert info is not None
    return info.get("options") or {}


def test_prepare_creates_the_collection_with_the_validator_and_indexes(database):
    _, db = database
    collection = db[COLLECTION]
    store = _store(db.name)
    store._prepare(collection)

    assert _options(db)["validator"] == {
        "$jsonSchema": ANALYSIS_CONTEXT_JSON_SCHEMA
    }
    assert _options(db)["validationLevel"] == "strict"
    assert _options(db)["validationAction"] == "error"
    names = set(collection.index_information())
    assert {index["name"] for index in ANALYSIS_CONTEXT_INDEXES} <= names


def test_prepare_adds_the_validator_to_an_existing_compatible_collection(database):
    _, db = database
    collection = db[COLLECTION]
    collection.insert_one(_document())
    assert _options(db) == {}

    store = _store(db.name)
    store._prepare(collection)

    assert _options(db)["validator"] == {
        "$jsonSchema": ANALYSIS_CONTEXT_JSON_SCHEMA
    }
    assert collection.count_documents({}) == 1


def test_prepare_refuses_incompatible_documents_without_touching_them(database):
    _, db = database
    collection = db[COLLECTION]
    bad = _document(anomaly_id="no-es-un-uuid")
    collection.insert_one(bad)

    store = _store(db.name)
    with pytest.raises(MongoUnavailable, match="documento incompatible"):
        store._prepare(collection)

    assert _options(db) == {}  # the validator was not applied
    assert collection.count_documents({}) == 1
    assert collection.find_one({})["anomaly_id"] == "no-es-un-uuid"


def test_the_validator_rejects_documents_that_do_not_match(database):
    _, db = database
    collection = db[COLLECTION]
    _store(db.name)._prepare(collection)

    with pytest.raises(pymongo.errors.WriteError):
        collection.insert_one(_document(score="texto"))

    collection.insert_one(_document())


def test_saving_the_same_anomaly_twice_updates_one_document(database):
    _, db = database
    store = _store(db.name)
    store._client = db.client
    first = _document()
    assert store.save_analysis_context_sync(first) is True
    assert store.save_analysis_context_sync({**first, "score": 5.0}) is True
    collection = db[COLLECTION]
    assert collection.count_documents({}) == 1
    assert collection.find_one({"anomaly_id": first["anomaly_id"]})["score"] == 5.0
