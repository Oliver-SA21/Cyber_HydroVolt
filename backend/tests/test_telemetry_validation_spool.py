"""Per-record telemetry validation and the local JSONL spool.

PostgreSQL outages are simulated with mocks at the service layer (after the
request was authenticated); no real server is needed. See ``Outage``.
"""

from __future__ import annotations

import json
import shutil
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select
from sqlalchemy.exc import DataError, IntegrityError, OperationalError

from backend.config import Settings
from backend.main import create_app
from backend.models import Measurement, OutboxMessage
from backend.services import telemetry
from backend.services.telemetry import ReplayReport, replay_spool
from backend.services.telemetry_spool import (
    SPOOL_FULL,
    SPOOL_UNAVAILABLE,
    SpoolEntry,
    TelemetrySpool,
)

from .conftest import ADMIN_PASSWORD, ADMIN_USERNAME

URL = "/api/v1/telemetry/measurements:batch"
NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)


def _iso(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


def _rec(sensor: dict, n: int, **overrides) -> dict:
    record = {
        "sensor_id": sensor["id"],
        "observed_at": _iso(NOW + timedelta(seconds=n)),
        "value": 10.0 + n,
        "unit": sensor["unit"],
        "source_id": f"spool:{n}",
    }
    record.update(overrides)
    return record


def _post(client, headers, records):
    return client.post(URL, headers=headers, json={"measurements": records})


def _count(client, model) -> int:
    with client.app.state.session_factory() as db:
        return db.scalar(select(func.count()).select_from(model)) or 0


def _source_ids(client) -> list[str]:
    with client.app.state.session_factory() as db:
        return sorted(db.scalars(select(Measurement.source_id)))


def _spool(client) -> TelemetrySpool:
    return client.app.state.telemetry_spool


def _pending_lines(client) -> int:
    return _spool(client).usage()[1]


def _replay(client) -> ReplayReport:
    return replay_spool(
        client.app.state.session_factory,
        client.app.state.settings,
        _spool(client),
        mongo_store=client.app.state.mongo_store,
    )


def _down_error() -> OperationalError:
    return OperationalError("SELECT 1", {}, ConnectionError("connection refused"))


class Outage:
    """Switchable PostgreSQL failure, injected after authentication."""

    def __init__(self, monkeypatch) -> None:
        self.mode: str | None = None  # None | "down" | "commit_lost"
        real_load = telemetry._load_sensors
        real_persist = telemetry.persist_records

        def load(db, sensor_ids):
            if self.mode == "down":
                raise _down_error()
            return real_load(db, sensor_ids)

        def persist(db, candidates, outcome):
            if self.mode == "down":
                raise _down_error()
            real_persist(db, candidates, outcome)
            if self.mode == "commit_lost":
                # The commit reached the server but the client lost the answer.
                raise _down_error()

        monkeypatch.setattr(telemetry, "_load_sensors", load)
        monkeypatch.setattr(telemetry, "persist_records", persist)

    def down(self) -> None:
        self.mode = "down"

    def up(self) -> None:
        self.mode = None


@pytest.fixture()
def outage(monkeypatch) -> Outage:
    return Outage(monkeypatch)


@pytest.fixture()
def make_client(settings):
    """Build clients with settings overrides; closes them at teardown."""
    opened: list[TestClient] = []

    def factory(**overrides) -> TestClient:
        app = create_app(settings.model_copy(update=overrides))
        test_client = TestClient(app)
        test_client.__enter__()
        opened.append(test_client)
        return test_client

    yield factory
    for test_client in opened:
        test_client.__exit__(None, None, None)


def _login(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/token", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


def _sensor(client, headers) -> dict:
    return client.get("/api/v1/sensors", headers=headers).json()["data"][0]


# ---------------------------------------------------------------------------
# Individual validation
# ---------------------------------------------------------------------------
def test_fully_valid_batch(client, auth_headers, demo_sensor):
    response = _post(client, auth_headers, [_rec(demo_sensor, n) for n in range(3)])
    assert response.status_code == 202, response.text
    data = response.json()["data"]
    assert (data["accepted"], data["pending"], data["rejected"], data["duplicates"]) == (3, 0, 0, 0)
    assert data["not_stored"] == 0 and len(data["measurement_ids"]) == 3
    assert data["rejections"] == [] and data["pending_items"] == []
    assert _count(client, Measurement) == 3
    assert _count(client, OutboxMessage) >= 3  # the outbox still records each persisted row
    assert not _spool(client).has_pending()


def test_fully_invalid_batch_reports_every_reason(client, auth_headers, demo_sensor):
    records = [
        _rec(demo_sensor, 1, sensor_id="00000000-0000-4000-8000-0000000000ff"),  # unknown sensor
        _rec(demo_sensor, 2, unit="litros"),  # wrong unit
        {k: v for k, v in _rec(demo_sensor, 3).items() if k != "value"},  # missing field
        _rec(demo_sensor, 4, extra="nope"),  # extra field
        "no soy un objeto",  # not an object
        _rec(demo_sensor, 6, value="abc"),  # not numeric
        _rec(demo_sensor, 7, observed_at=12345),  # unparseable timestamp
        _rec(demo_sensor, 8, sequence=-1),
    ]
    response = _post(client, auth_headers, records)
    assert response.status_code == 202, response.text
    data = response.json()["data"]
    assert data["accepted"] == 0 and data["rejected"] == len(records)
    assert data["pending"] == 0 and data["not_stored"] == 0
    by_index = {item["index"]: item for item in data["rejections"]}
    assert sorted(by_index) == list(range(len(records)))
    assert by_index[0]["code"] == "UNKNOWN_SENSOR"
    assert by_index[1]["code"] == "UNIT_MISMATCH"
    assert all(by_index[i]["code"] == "INVALID_RECORD" for i in (2, 3, 4, 5, 6, 7))
    assert all(item["reason"] for item in data["rejections"])
    assert by_index[1]["source_id"] == "spool:2"
    assert _count(client, Measurement) == 0


def test_mixed_batch_is_processed_partially(client, auth_headers, demo_sensor):
    records = [
        _rec(demo_sensor, 1),
        _rec(demo_sensor, 2, unit="litros"),
        _rec(demo_sensor, 3),
        {"sensor_id": "no-es-uuid", "source_id": "x"},
        _rec(demo_sensor, 5),
    ]
    response = _post(client, auth_headers, records)
    assert response.status_code == 202, response.text
    data = response.json()["data"]
    assert data["accepted"] == 3 and data["rejected"] == 2
    assert sorted(item["index"] for item in data["rejections"]) == [1, 3]
    assert _source_ids(client) == ["spool:1", "spool:3", "spool:5"]


def test_value_outside_operating_range_is_stored_not_rejected(client, auth_headers, demo_sensor):
    response = _post(client, auth_headers, [_rec(demo_sensor, 1, value=1e9)])
    data = response.json()["data"]
    assert response.status_code == 202 and data["accepted"] == 1 and data["rejected"] == 0


def test_duplicates_inside_the_same_batch_are_reported(client, auth_headers, demo_sensor):
    records = [_rec(demo_sensor, 1), _rec(demo_sensor, 2), _rec(demo_sensor, 1, value=99.0)]
    data = _post(client, auth_headers, records).json()["data"]
    assert data["accepted"] == 2 and data["duplicates"] == 1
    assert data["duplicate_items"][0]["index"] == 2
    assert data["duplicate_items"][0]["code"] == "DUPLICATE_IN_BATCH"


def test_previously_stored_duplicates_are_skipped_without_changing_originals(
    client, auth_headers, demo_sensor
):
    assert _post(client, auth_headers, [_rec(demo_sensor, 1, value=5.0)]).json()["data"]["accepted"] == 1
    replayed = _post(client, auth_headers, [_rec(demo_sensor, 1, value=77.0), _rec(demo_sensor, 2)])
    data = replayed.json()["data"]
    assert data["accepted"] == 1 and data["duplicates"] == 1
    assert data["duplicate_items"][0]["code"] == "DUPLICATE_STORED"
    with client.app.state.session_factory() as db:
        stored = db.scalar(select(Measurement).where(Measurement.source_id == "spool:1"))
        assert stored.value == 5.0  # the original was not modified


def _poison_inserts(source_id: str, error_factory):
    def listener(mapper, connection, target):
        if target.source_id == source_id:
            raise error_factory()

    event.listen(Measurement, "before_insert", listener)
    return lambda: event.remove(Measurement, "before_insert", listener)


def test_individual_storage_errors_do_not_cancel_the_rest(client, auth_headers, demo_sensor):
    remove = _poison_inserts("spool:2", lambda: DataError("INSERT", {}, Exception("value too wide")))
    remove_integrity = _poison_inserts(
        "spool:4", lambda: IntegrityError("INSERT", {}, Exception("constraint"))
    )
    try:
        records = [_rec(demo_sensor, n) for n in range(1, 6)]
        response = _post(client, auth_headers, records)
    finally:
        remove()
        remove_integrity()
    assert response.status_code == 202, response.text
    data = response.json()["data"]
    assert data["accepted"] == 3 and data["rejected"] == 2
    assert {item["index"] for item in data["rejections"]} == {1, 3}
    assert all(item["code"] == "STORAGE_REJECTED" for item in data["rejections"])
    assert _source_ids(client) == ["spool:1", "spool:3", "spool:5"]


def test_concurrent_duplicate_integrity_error_is_a_duplicate(
    client, auth_headers, demo_sensor, monkeypatch
):
    remove = _poison_inserts("spool:2", lambda: IntegrityError("INSERT", {}, Exception("unique")))
    monkeypatch.setattr(telemetry, "_key_exists", lambda db, key: key[1] == "spool:2")
    try:
        data = _post(client, auth_headers, [_rec(demo_sensor, 1), _rec(demo_sensor, 2)]).json()["data"]
    finally:
        remove()
    assert data["accepted"] == 1 and data["duplicates"] == 1 and data["rejected"] == 0


def test_envelope_errors_still_return_422(client, auth_headers):
    assert client.post(URL, headers=auth_headers, json={"measurements": []}).status_code == 422
    assert client.post(URL, headers=auth_headers, json={"measurements": "x"}).status_code == 422
    assert client.post(URL, headers=auth_headers, json={}).status_code == 422
    too_many = [{"a": i} for i in range(501)]
    assert client.post(URL, headers=auth_headers, json={"measurements": too_many}).status_code == 422


# ---------------------------------------------------------------------------
# Spool: PostgreSQL available / unavailable
# ---------------------------------------------------------------------------
def test_postgres_available_never_touches_the_spool(client, auth_headers, demo_sensor, outage):
    data = _post(client, auth_headers, [_rec(demo_sensor, 1)]).json()["data"]
    assert data["accepted"] == 1 and data["pending"] == 0
    assert not Path(client.app.state.settings.telemetry_spool_dir).exists()


def test_outage_keeps_valid_records_pending_and_never_claims_persistence(
    client, auth_headers, demo_sensor, outage
):
    outbox_before = _count(client, OutboxMessage)
    outage.down()
    records = [_rec(demo_sensor, 1), _rec(demo_sensor, 2, value="abc"), _rec(demo_sensor, 3)]
    response = _post(client, auth_headers, records)
    data = response.json()["data"]
    assert response.status_code == 202
    assert data["accepted"] == 0 and data["measurement_ids"] == []  # nothing is confirmed
    assert data["pending"] == 2 and [i["index"] for i in data["pending_items"]] == [0, 2]
    assert data["rejected"] == 1 and data["rejections"][0]["code"] == "INVALID_RECORD"
    assert data["not_stored"] == 0 and data["duplicates"] == 0
    outage.up()
    assert _count(client, Measurement) == 0
    assert _count(client, OutboxMessage) == outbox_before
    assert _pending_lines(client) == 2


def test_catalog_checked_records_pending_after_a_failure_during_persistence(
    client, auth_headers, demo_sensor, monkeypatch
):
    real = telemetry.persist_records

    def failing(db, candidates, outcome):
        raise _down_error()

    monkeypatch.setattr(telemetry, "persist_records", failing)
    records = [_rec(demo_sensor, 1), _rec(demo_sensor, 2, unit="litros")]
    data = _post(client, auth_headers, records).json()["data"]
    # The catalog was reachable, so the invalid unit is rejected right away.
    assert data["rejected"] == 1 and data["rejections"][0]["code"] == "UNIT_MISMATCH"
    assert data["pending"] == 1 and data["accepted"] == 0
    monkeypatch.setattr(telemetry, "persist_records", real)
    report = _replay(client)
    assert report.persisted == 1 and _source_ids(client) == ["spool:1"]


def test_recovery_when_postgres_returns(client, auth_headers, demo_sensor, outage):
    outage.down()
    first = _post(client, auth_headers, [_rec(demo_sensor, n) for n in range(1, 4)]).json()["data"]
    assert first["pending"] == 3
    still_down = _replay(client)  # nothing may be touched while PostgreSQL is down
    assert still_down.database_unavailable and still_down.persisted == 0
    assert _pending_lines(client) == 3

    outage.up()
    report = _replay(client)
    assert (report.persisted, report.duplicates, report.remaining) == (3, 0, 0)
    assert _source_ids(client) == ["spool:1", "spool:2", "spool:3"]
    assert _count(client, OutboxMessage) >= 3  # events are emitted only once persisted
    assert not _spool(client).has_pending()
    with client.app.state.session_factory() as db:
        stored = db.scalar(select(Measurement).where(Measurement.source_id == "spool:2"))
        assert stored.value == 12.0 and stored.unit == demo_sensor["unit"]


def test_recovery_after_api_restart(tmp_path, settings):
    database = f"sqlite+pysqlite:///{tmp_path / 'restart.db'}"
    overrides = {"database_url": database}
    first = TestClient(create_app(settings.model_copy(update=overrides)))
    with first:
        headers = _login(first)
        sensor = _sensor(first, headers)
        real = telemetry.persist_records
        telemetry.persist_records = lambda *a, **k: (_ for _ in ()).throw(_down_error())
        try:
            data = _post(first, headers, [_rec(sensor, n) for n in range(1, 4)]).json()["data"]
        finally:
            telemetry.persist_records = real
        assert data["pending"] == 3 and _count(first, Measurement) == 0
    assert any(Path(settings.telemetry_spool_dir).glob("pending-*.jsonl"))

    # "Restart": a brand-new application over the same database and spool directory.
    second = TestClient(create_app(settings.model_copy(update=overrides)))
    with second:
        assert _source_ids(second) == ["spool:1", "spool:2", "spool:3"]
        assert not _spool(second).has_pending()


def test_replay_never_duplicates(client, auth_headers, demo_sensor, outage, monkeypatch):
    outage.down()
    _post(client, auth_headers, [_rec(demo_sensor, 1), _rec(demo_sensor, 2)])
    outage.up()

    # Crash right after PostgreSQL confirmed but before the spool was updated.
    def crash(self, path, remaining):
        raise OSError("disk went away")

    with monkeypatch.context() as patch:
        patch.setattr(TelemetrySpool, "rewrite_segment", crash)
        _replay(client)
    assert _source_ids(client) == ["spool:1", "spool:2"] and _pending_lines(client) == 2

    report = _replay(client)  # the same records are found as duplicates and dropped
    assert report.duplicates == 2 and report.persisted == 0 and report.remaining == 0
    assert _source_ids(client) == ["spool:1", "spool:2"]
    assert _replay(client).changed is False  # a third pass is a no-op


def test_lost_commit_acknowledgement_does_not_duplicate(client, auth_headers, demo_sensor, outage):
    outage.mode = "commit_lost"
    data = _post(client, auth_headers, [_rec(demo_sensor, 1)]).json()["data"]
    assert data["accepted"] == 0 and data["pending"] == 1  # unconfirmed => never "accepted"
    outage.up()
    report = _replay(client)
    assert report.duplicates == 1 and _source_ids(client) == ["spool:1"]


def test_same_record_spooled_twice_is_persisted_once(client, auth_headers, demo_sensor, outage):
    outage.down()
    _post(client, auth_headers, [_rec(demo_sensor, 1)])
    _post(client, auth_headers, [_rec(demo_sensor, 1)])  # client retried while pending
    outage.up()
    report = _replay(client)
    assert report.persisted == 1 and report.duplicates == 1
    assert _source_ids(client) == ["spool:1"]


def test_catalog_validation_deferred_until_replay(client, auth_headers, demo_sensor, outage):
    outage.down()
    ghost = "00000000-0000-4000-8000-0000000000aa"
    data = _post(
        client, auth_headers, [_rec(demo_sensor, 1), _rec(demo_sensor, 2, sensor_id=ghost)]
    ).json()["data"]
    assert data["pending"] == 2  # PostgreSQL could not tell yet
    outage.up()
    report = _replay(client)
    assert report.persisted == 1 and report.rejected == 1 and report.remaining == 0
    assert _source_ids(client) == ["spool:1"]
    rejected = list((_spool(client).quarantine_dir).glob("rejected-*.jsonl"))
    assert len(rejected) == 1
    line = json.loads(rejected[0].read_text(encoding="utf-8").splitlines()[0])
    assert line["code"] == "UNKNOWN_SENSOR" and line["record"]["source_id"] == "spool:2"


def test_poison_record_is_quarantined_after_max_attempts(
    make_client, outage, tmp_path
):
    client = make_client(telemetry_spool_max_attempts=2)
    headers = _login(client)
    sensor = _sensor(client, headers)
    outage.down()
    _post(client, headers, [_rec(sensor, 1), _rec(sensor, 2)])
    outage.up()
    remove = _poison_inserts("spool:2", lambda: DataError("INSERT", {}, Exception("bad")))
    try:
        first = _replay(client)
        assert first.persisted == 1 and first.failed == 0 and first.remaining == 1
        second = _replay(client)
    finally:
        remove()
    assert second.failed == 1 and second.remaining == 0
    failed = list(_spool(client).quarantine_dir.glob("failed-*.jsonl"))
    assert len(failed) == 1 and "spool:2" in failed[0].read_text(encoding="utf-8")
    assert _source_ids(client) == ["spool:1"]


def test_corrupt_lines_do_not_interrupt_recovery(client, auth_headers, demo_sensor, outage):
    outage.down()
    _post(client, auth_headers, [_rec(demo_sensor, 1), _rec(demo_sensor, 2)])
    _post(client, auth_headers, [_rec(demo_sensor, 3)])
    outage.up()
    spool = _spool(client)
    first_segment, second_segment = spool.pending_segments()
    good_lines = first_segment.read_text(encoding="utf-8").splitlines()
    tampered = json.loads(good_lines[1])
    tampered["record"]["value"] = 999999.0  # checksum no longer matches
    first_segment.write_text(
        "\n".join(
            [
                good_lines[0],
                "{esto no es json",
                json.dumps(tampered),
                '{"v":1,"id":"x"}',
                "",
            ]
        ),
        encoding="utf-8",
    )
    # Binary garbage + a truncated tail line in the other segment.
    with second_segment.open("ab") as handle:
        handle.write(b"\xff\xfe\x00garbage\n")
        handle.write(b'{"v":1,"id":"cut')

    report = _replay(client)
    assert report.persisted == 2  # spool:1 and spool:3
    assert report.corrupt == 5
    assert _source_ids(client) == ["spool:1", "spool:3"]
    assert not spool.has_pending()  # damaged lines left the spool, preserved in quarantine
    quarantined = list(spool.quarantine_dir.glob("corrupt-*.jsonl"))
    assert len(quarantined) == 1
    assert len(quarantined[0].read_text(encoding="utf-8").splitlines()) == 5


def test_unreadable_segment_is_skipped_not_fatal(client, auth_headers, demo_sensor, outage, monkeypatch):
    outage.down()
    _post(client, auth_headers, [_rec(demo_sensor, 1)])
    _post(client, auth_headers, [_rec(demo_sensor, 2)])
    outage.up()
    blocked, _ = _spool(client).pending_segments()
    real_open = Path.open

    def guarded(self, *args, **kwargs):
        if self.name == blocked.name:
            raise PermissionError("denied")
        return real_open(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", guarded)
        report = _replay(client)
    assert report.unreadable_files == 1 and report.persisted == 1
    assert _source_ids(client) == ["spool:2"]
    assert blocked.exists()  # unreadable data is left in place, never deleted
    assert _replay(client).persisted == 1  # recovered once it is readable again


def test_only_one_replay_runs_at_a_time(client, outage, auth_headers, demo_sensor):
    outage.down()
    _post(client, auth_headers, [_rec(demo_sensor, 1)])
    outage.up()
    spool = _spool(client)
    assert spool.begin_replay()
    try:
        assert _replay(client).skipped is True
        assert _pending_lines(client) == 1
    finally:
        spool.end_replay()
    assert _replay(client).persisted == 1


# ---------------------------------------------------------------------------
# Spool: failures and limits
# ---------------------------------------------------------------------------
def test_missing_directory_is_created_on_demand(client, auth_headers, demo_sensor, outage):
    directory = Path(client.app.state.settings.telemetry_spool_dir)
    assert not directory.exists()
    outage.down()
    assert _post(client, auth_headers, [_rec(demo_sensor, 1)]).json()["data"]["pending"] == 1
    assert directory.is_dir()


def test_blocked_directory_reports_records_as_not_stored(
    make_client, outage, tmp_path
):
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("a file where the spool directory should be", encoding="utf-8")
    client = make_client(telemetry_spool_dir=str(blocker / "spool"))
    headers = _login(client)
    sensor = _sensor(client, headers)
    outage.down()
    response = _post(client, headers, [_rec(sensor, 1), _rec(sensor, 2)])
    data = response.json()["data"]
    assert response.status_code == 503 and response.headers["Retry-After"]
    assert data["pending"] == 0 and data["accepted"] == 0 and data["not_stored"] == 2
    assert {item["code"] for item in data["unstored_items"]} == {SPOOL_UNAVAILABLE}


def test_permission_denied_on_the_spool_directory(client, auth_headers, demo_sensor, outage, monkeypatch):
    def denied(self, *args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "mkdir", denied)
    outage.down()
    response = _post(client, auth_headers, [_rec(demo_sensor, 1)])
    data = response.json()["data"]
    assert response.status_code == 503 and data["not_stored"] == 1 and data["pending"] == 0
    assert data["unstored_items"][0]["code"] == SPOOL_UNAVAILABLE
    stats = _spool(client).stats()
    assert "PermissionError" in stats["last_error"]


def test_record_limit_reports_spool_full_and_keeps_existing_data(
    make_client, outage, caplog
):
    client = make_client(telemetry_spool_max_records=2)
    headers = _login(client)
    sensor = _sensor(client, headers)
    outage.down()
    with caplog.at_level("ERROR"):
        response = _post(client, headers, [_rec(sensor, n) for n in range(1, 5)])
    data = response.json()["data"]
    assert response.status_code == 503
    assert data["pending"] == 2 and data["not_stored"] == 2 and data["accepted"] == 0
    assert {item["code"] for item in data["unstored_items"]} == {SPOOL_FULL}
    assert [item["index"] for item in data["unstored_items"]] == [2, 3]
    assert _spool(client).stats()["limit_reached"] is True
    assert any("lleno" in message for message in caplog.messages)
    again = _post(client, headers, [_rec(sensor, 9)]).json()["data"]
    assert again["not_stored"] == 1 and _pending_lines(client) == 2  # nothing was discarded

    outage.up()
    assert _replay(client).persisted == 2
    outage.down()
    assert _post(client, headers, [_rec(sensor, 10)]).json()["data"]["pending"] == 1  # room again
    assert _spool(client).stats()["limit_reached"] is False


def test_byte_limit(make_client, outage):
    client = make_client(telemetry_spool_max_bytes=700)
    headers = _login(client)
    sensor = _sensor(client, headers)
    outage.down()
    data = _post(client, headers, [_rec(sensor, n) for n in range(1, 8)]).json()["data"]
    assert 0 < data["pending"] < 7 and data["not_stored"] == 7 - data["pending"]
    assert _spool(client).usage()[0] <= 700


def test_low_disk_space_is_treated_as_full(client, auth_headers, demo_sensor, outage, monkeypatch):
    usage = shutil.disk_usage(".")
    monkeypatch.setattr(
        shutil, "disk_usage", lambda path: type(usage)(usage.total, usage.total, 10)
    )
    client.app.state.telemetry_spool.min_free_bytes = 1024 * 1024
    outage.down()
    data = _post(client, auth_headers, [_rec(demo_sensor, 1)]).json()["data"]
    assert data["not_stored"] == 1 and data["unstored_items"][0]["code"] == SPOOL_FULL
    assert "disco" in data["unstored_items"][0]["reason"]


def test_individual_spool_storage_failure_does_not_stop_the_rest(
    client, auth_headers, demo_sensor, outage, monkeypatch
):
    real = SpoolEntry.to_line

    def flaky(self):
        if self.record["source_id"] == "spool:2":
            raise OSError("write failed")
        return real(self)

    monkeypatch.setattr(SpoolEntry, "to_line", flaky)
    outage.down()
    response = _post(client, auth_headers, [_rec(demo_sensor, n) for n in range(1, 4)])
    data = response.json()["data"]
    assert response.status_code == 503
    assert [item["index"] for item in data["pending_items"]] == [0, 2]
    assert [item["index"] for item in data["unstored_items"]] == [1]
    assert _pending_lines(client) == 2


def test_spool_disabled_surfaces_the_database_failure(make_client, outage):
    client = make_client(telemetry_spool_enabled=False)
    headers = _login(client)
    sensor = _sensor(client, headers)
    outage.down()
    response = _post(client, headers, [_rec(sensor, 1)])
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert not Path(client.app.state.settings.telemetry_spool_dir).exists()


def test_periodic_worker_recovers_without_a_restart(make_client, outage):
    client = make_client(telemetry_spool_worker_enabled=True, telemetry_spool_replay_seconds=0.1)
    headers = _login(client)
    sensor = _sensor(client, headers)
    outage.down()
    assert _post(client, headers, [_rec(sensor, 1)]).json()["data"]["pending"] == 1
    outage.up()
    deadline = time.monotonic() + 10
    while _spool(client).has_pending() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not _spool(client).has_pending()
    assert _source_ids(client) == ["spool:1"]


# ---------------------------------------------------------------------------
# Spool file format and contract
# ---------------------------------------------------------------------------
def test_spool_lines_are_integrity_checked(tmp_path):
    spool = TelemetrySpool(tmp_path, max_bytes=10_000, max_records=10, min_free_bytes=0)
    entry = SpoolEntry(record={"sensor_id": "s", "source_id": "a", "value": 1.0})
    assert spool.append([entry])[0].stored
    segment = spool.pending_segments()[0]
    parsed = SpoolEntry.from_line(segment.read_bytes().strip())
    assert parsed.record == entry.record and parsed.attempts == 0
    with pytest.raises(ValueError):
        SpoolEntry.from_line(segment.read_bytes().replace(b'"value":1.0', b'"value":2.0'))


def test_rewrite_is_atomic_and_leftovers_are_cleaned(tmp_path):
    spool = TelemetrySpool(tmp_path, max_bytes=10_000, max_records=10, min_free_bytes=0)
    spool.append([SpoolEntry(record={"n": n}) for n in range(3)])
    segment = spool.pending_segments()[0]
    read = spool.read_segment(segment)
    spool.rewrite_segment(segment, read.entries[:1])
    assert len(spool.read_segment(segment).entries) == 1
    (tmp_path / "pending-x.jsonl.tmp").write_text("half written", encoding="utf-8")
    spool.startup_cleanup()
    assert not list(tmp_path.glob("*.tmp"))
    spool.rewrite_segment(segment, [])
    assert not spool.has_pending()


def test_quarantine_is_bounded(tmp_path):
    spool = TelemetrySpool(tmp_path, max_bytes=1000, max_records=10, min_free_bytes=0)
    spool.quarantine_max_bytes = 300
    written = spool.quarantine("corrupt", [{"raw": "x" * 100} for _ in range(10)])
    assert 0 < written < 10
    assert spool._quarantine_bytes() <= 300


def test_openapi_documents_individual_results(client):
    from .test_contracts import OPENAPI, _load

    document = _load(OPENAPI)
    schemas = document["components"]["schemas"]
    fields = set(schemas["BatchResult"]["properties"]["data"]["properties"])
    assert {
        "accepted", "pending", "duplicates", "rejected", "not_stored", "measurement_ids",
        "rejections", "duplicate_items", "pending_items", "unstored_items",
    } <= fields
    documented = document["paths"]["/telemetry/measurements:batch"]["post"]["responses"]
    assert {"202", "503"} <= set(documented)
    generated = client.app.openapi()["paths"]["/api/v1/telemetry/measurements:batch"]["post"]
    assert {"202", "503"} <= set(generated["responses"])
    live = client.app.openapi()["components"]["schemas"]["BatchResultData"]["properties"]
    assert fields == set(live)
    # The OpenAPI contract and the implementation agree on the item schema.
    item = client.app.openapi()["components"]["schemas"]["MeasurementBatch"]["properties"][
        "measurements"
    ]["items"]
    assert set(item["required"]) == set(schemas["MeasurementInput"]["required"])
