"""Request-schema nullability must match the canonical OpenAPI contract.

The canonical YAML is hand-written; the Pydantic models generate the runtime
schema. This test guards the seam: a field documented as non-nullable must not
silently accept an explicit ``null`` (which used to produce a 200 with no
change). Nullable fields, such as a device ``description`` that can be cleared,
must keep accepting ``null``.
"""

from __future__ import annotations

from pathlib import Path
from typing import get_args

import pytest
import yaml
from pydantic import ValidationError

from backend import schemas
from backend.schemas import Role
from backend.security import ALLOWED_ROLES

REPO_ROOT = Path(__file__).resolve().parents[2]
OPENAPI = REPO_ROOT / "docs" / "08_api" / "openapi.yaml"

# Canonical component name -> Pydantic model that implements the request body.
# ``EventCreate`` is documented as ``allOf: [EventBase]``; its fields are
# declared in ``EventBase`` and inherited by ``schemas.EventCreate``.
REQUEST_SCHEMAS = {
    "UserCreate": schemas.UserCreate,
    "UserPatch": schemas.UserPatch,
    "DeviceCreate": schemas.DeviceCreate,
    "DevicePatch": schemas.DevicePatch,
    "SensorCreate": schemas.SensorCreate,
    "SensorPatch": schemas.SensorPatch,
    "MeasurementInput": schemas.MeasurementInput,
    "EventBase": schemas.EventCreate,
    "AlertPatch": schemas.AlertPatch,
    "AlertObservationCreate": schemas.AlertObservationCreate,
    "ReportCreate": schemas.ReportCreate,
}


def _load() -> dict:
    with OPENAPI.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _canonical_allows_null(prop: dict) -> bool:
    declared = prop.get("type")
    if declared is None:
        # ``$ref`` / ``allOf`` without a type: no explicit null.
        return "null" in prop.get("enum", [])
    types = declared if isinstance(declared, list) else [declared]
    return "null" in types


def _implementation_allows_null(prop: dict) -> bool:
    if prop.get("type") == "null":
        return True
    if isinstance(prop.get("type"), list) and "null" in prop["type"]:
        return True
    return any(option.get("type") == "null" for option in prop.get("anyOf", []))


def test_role_literal_matches_security_matrix():
    assert set(get_args(Role)) == ALLOWED_ROLES


def test_request_fields_nullability_matches_canonical_contract():
    document = _load()["components"]["schemas"]
    problems: list[str] = []
    for canonical_name, model in REQUEST_SCHEMAS.items():
        canonical_props = document[canonical_name].get("properties", {})
        implementation_props = model.model_json_schema().get("properties", {})
        for field, canonical_prop in canonical_props.items():
            if field not in implementation_props:
                problems.append(f"{canonical_name}.{field}: missing in implementation")
                continue
            expected = _canonical_allows_null(canonical_prop)
            actual = _implementation_allows_null(implementation_props[field])
            if expected != actual:
                problems.append(
                    f"{canonical_name}.{field}: canonical nullable={expected}, "
                    f"implementation nullable={actual}"
                )
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize(
    "model, payload",
    [
        (schemas.UserPatch, {"display_name": None}),
        (schemas.UserPatch, {"is_active": None}),
        (schemas.UserPatch, {"roles": None}),
        (schemas.DevicePatch, {"name": None}),
        (schemas.DevicePatch, {"status": None}),
        (schemas.SensorPatch, {"name": None}),
        (schemas.SensorPatch, {"status": None}),
        (schemas.AlertPatch, {"status": "attended", "resolution_note": None}),
        (schemas.EventCreate, {"device_id": None}),
        (schemas.EventCreate, {"source": None}),
        (schemas.EventCreate, {"metadata": None}),
        (schemas.MeasurementInput, {"sequence": None}),
        (schemas.ReportCreate, {"filters": None}),
    ],
)
def test_non_nullable_request_fields_reject_explicit_null(model, payload):
    base: dict = {}
    if model is schemas.EventCreate:
        base = {
            "event_type": "prueba",
            "occurred_at": "2026-01-01T00:00:00Z",
            "severity": "info",
            "description": "Evento de prueba",
        }
    elif model is schemas.MeasurementInput:
        base = {
            "sensor_id": "00000000-0000-4000-8000-000000000001",
            "observed_at": "2026-01-01T00:00:00Z",
            "value": 1.0,
            "unit": "m3/s",
            "source_id": "test:1",
        }
    elif model is schemas.ReportCreate:
        base = {
            "report_type": "telemetry",
            "from": "2026-01-01T00:00:00Z",
            "to": "2026-01-02T00:00:00Z",
        }
    with pytest.raises(ValidationError):
        model.model_validate({**base, **payload})


def test_device_patch_accepts_null_description_to_clear_it():
    model = schemas.DevicePatch.model_validate({"description": None})
    assert "description" in model.model_fields_set
    assert model.description is None


def test_null_only_patch_is_rejected_by_the_api(client, auth_headers):
    created = client.post(
        "/api/v1/devices",
        headers=auth_headers,
        json={"code": "DEV-NULL-01", "name": "Dispositivo", "description": "Presente"},
    )
    assert created.status_code == 201, created.text
    device_id = created.json()["data"]["id"]

    rejected = client.patch(
        f"/api/v1/devices/{device_id}",
        headers=auth_headers,
        json={"name": None},
    )
    assert rejected.status_code == 422
    assert rejected.json()["error"]["code"] == "VALIDATION_ERROR"

    cleared = client.patch(
        f"/api/v1/devices/{device_id}",
        headers=auth_headers,
        json={"description": None},
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["data"]["description"] is None
