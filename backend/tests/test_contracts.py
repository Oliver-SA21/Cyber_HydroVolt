"""Contract-to-implementation consistency checks.

These tests do not replace Spectral or the AsyncAPI CLI; they assert that the
documented paths, transitions and event names match the running application.
"""

from __future__ import annotations

from pathlib import Path
from typing import get_args

import yaml

from backend.schemas import AlertStatus, ReportFormat
from backend.services.alerts import ALLOWED_TRANSITIONS
from backend.ws import EVENT_CHANNEL

REPO_ROOT = Path(__file__).resolve().parents[2]
OPENAPI = REPO_ROOT / "docs" / "08_api" / "openapi.yaml"
ASYNCAPI = REPO_ROOT / "docs" / "08_api" / "asyncapi.yaml"


def _load(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _walk(node):
    if isinstance(node, dict):
        if "$ref" in node:
            yield node["$ref"]
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _resolve_pointer(document: dict, ref: str):
    assert ref.startswith("#/"), f"Only local refs are supported: {ref}"
    current = document
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        assert isinstance(current, dict) and part in current, f"Broken $ref: {ref}"
        current = current[part]
    return current


def test_openapi_is_valid_yaml_and_all_refs_resolve():
    document = _load(OPENAPI)
    assert document["openapi"].startswith("3.")
    refs = list(_walk(document))
    assert refs, "The OpenAPI document should contain $ref entries"
    for ref in refs:
        assert _resolve_pointer(document, ref) is not None


def test_asyncapi_is_valid_yaml_and_all_refs_resolve():
    document = _load(ASYNCAPI)
    assert document["asyncapi"].startswith("3.")
    for ref in _walk(document):
        assert _resolve_pointer(document, ref) is not None


def test_documented_rest_paths_match_implementation(client):
    document = _load(OPENAPI)
    documented = set(document["paths"])
    implemented = {
        path.removeprefix("/api/v1")
        for path in client.app.openapi()["paths"]
    }
    assert documented == implemented


def test_documented_methods_match_implementation(client):
    document = _load(OPENAPI)
    implementation = {
        path.removeprefix("/api/v1"): item
        for path, item in client.app.openapi()["paths"].items()
    }
    methods = {"get", "post", "patch", "put", "delete"}
    for path, item in document["paths"].items():
        documented_methods = methods.intersection(item)
        implemented_methods = methods.intersection(implementation[path])
        assert documented_methods == implemented_methods, path


def test_operation_ids_match_documentation(client):
    document = _load(OPENAPI)
    implementation = {
        path.removeprefix("/api/v1"): item
        for path, item in client.app.openapi()["paths"].items()
    }
    methods = {"get", "post", "patch", "put", "delete"}
    for path, item in document["paths"].items():
        for method in methods.intersection(item):
            assert (
                implementation[path][method]["operationId"]
                == item[method]["operationId"]
            ), f"{method.upper()} {path}"


def _documented_parameters(document: dict, path_item: dict, operation: dict) -> set:
    parameters = set()
    declared = list(path_item.get("parameters", [])) + list(
        operation.get("parameters", [])
    )
    for parameter in declared:
        if "$ref" in parameter:
            parameter = _resolve_pointer(document, parameter["$ref"])
        parameters.add((parameter["name"], parameter["in"]))
    return parameters


def test_documented_parameters_match_implementation(client):
    document = _load(OPENAPI)
    implementation = {
        path.removeprefix("/api/v1"): item
        for path, item in client.app.openapi()["paths"].items()
    }
    methods = {"get", "post", "patch", "put", "delete"}
    for path, item in document["paths"].items():
        for method in methods.intersection(item):
            documented = _documented_parameters(document, item, item[method])
            implemented = {
                (parameter["name"], parameter["in"])
                for parameter in implementation[path][method].get("parameters", [])
            }
            assert documented == implemented, f"{method.upper()} {path}"


def test_signal_contracts_match_implementation():
    document = _load(OPENAPI)
    schemas = document["components"]["schemas"]
    assert set(schemas["AlertStatus"]["enum"]) == set(get_args(AlertStatus))
    transitions = {
        key: set(value)
        for key, value in schemas["AlertStatus"].get("x-allowed-transitions", {}).items()
    }
    assert transitions == {key: set(value) for key, value in ALLOWED_TRANSITIONS.items()}
    assert set(schemas["ReportCreate"]["properties"]["format"]["enum"]) == set(
        get_args(ReportFormat)
    )
    assert set(document["components"]["securitySchemes"]) >= {
        "BearerAuth",
        "jwtCookie",
        "EmitterAuth",
    }
    inherited = document["security"]
    assert {"BearerAuth": []} in inherited and {"jwtCookie": []} in inherited
    batch = document["paths"]["/telemetry/measurements:batch"]["post"]
    assert {"EmitterAuth": []} in batch["security"]


def test_generated_openapi_declares_documented_security(client):
    """``/openapi.json`` must expose the JWT schemes the canonical YAML declares."""
    documented = _load(OPENAPI)
    generated = client.app.openapi()
    generated_schemes = generated["components"]["securitySchemes"]
    for name, scheme in documented["components"]["securitySchemes"].items():
        assert name in generated_schemes, name
        for key in ("type", "scheme", "in", "name"):
            if key in scheme:
                assert generated_schemes[name].get(key) == scheme[key], (name, key)
    assert generated["security"] == documented["security"]
    login = generated["paths"]["/api/v1/auth/token"]["post"]
    assert login["security"] == []


def test_asyncapi_route_and_events_match_implementation(client):
    document = _load(ASYNCAPI)
    server = document["servers"]["local"]
    channel = document["channels"]["websocket"]
    ws_path = server["pathname"].rstrip("/") + channel["address"]
    assert ws_path == "/api/v1/ws"
    ws_routes = {
        route.path
        for route in client.app.routes
        if route.__class__.__name__ == "APIWebSocketRoute"
    }
    assert ws_path in ws_routes

    enum = set(
        document["components"]["schemas"]["ServerEnvelope"]["allOf"][1]["properties"][
            "type"
        ]["enum"]
    )
    expected = set(EVENT_CHANNEL) | {"subscription.ack", "subscription.removed", "pong"}
    assert enum == expected
