"""AUTH-01/AUTH-02 and USER-01 to USER-04."""

from __future__ import annotations

from datetime import datetime, timezone

from .conftest import ADMIN_PASSWORD, ADMIN_USERNAME


def test_login_requires_valid_credentials(client):
    assert client.post("/api/v1/auth/token", json={"username": "nadie", "password": "x"}).status_code == 401
    response = client.post(
        "/api/v1/auth/token", json={"username": ADMIN_USERNAME, "password": "incorrecta"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"
    assert "session" not in client.cookies


def test_login_sets_cookie_and_me(client):
    response = client.post(
        "/api/v1/auth/token",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 1800
    assert client.cookies.get("session") == body["access_token"]

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["data"]["username"] == ADMIN_USERNAME
    assert "password_hash" not in me.text


def test_protected_endpoint_without_token(client):
    response = client.get("/api/v1/alerts")
    assert response.status_code == 401
    error = response.json()["error"]
    assert error["code"] == "UNAUTHENTICATED"
    assert error["request_id"]
    assert response.headers["X-Request-ID"] == error["request_id"]


def test_user_crud_and_role_validation(client, auth_headers):
    created = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "tic",
            "password": "TicPassw0rd!Demo",
            "display_name": "Administrador TIC",
            "roles": ["admin_tic"],
        },
    )
    assert created.status_code == 201, created.text
    user = created.json()["data"]
    assert user["roles"] == ["admin_tic"]
    assert "password_hash" not in created.text

    duplicate = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "tic",
            "password": "TicPassw0rd!Demo",
            "display_name": "Duplicado",
            "roles": ["operator"],
        },
    )
    assert duplicate.status_code == 409

    invalid_role = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "raro",
            "password": "RaroPassw0rd!Demo",
            "display_name": "Raro",
            "roles": ["superuser"],
        },
    )
    assert invalid_role.status_code == 422

    # `analyst` and `viewer` are not approved roles and must be rejected.
    for removed_role in ("analyst", "viewer"):
        response = client.post(
            "/api/v1/users",
            headers=auth_headers,
            json={
                "username": f"usuario-{removed_role}",
                "password": "RemovedPassw0rd!Demo",
                "display_name": removed_role,
                "roles": [removed_role],
            },
        )
        assert response.status_code == 422, removed_role

    listed = client.get("/api/v1/users", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["page"]["total"] >= 2

    fetched = client.get(f"/api/v1/users/{user['id']}", headers=auth_headers)
    assert fetched.status_code == 200

    patched = client.patch(
        f"/api/v1/users/{user['id']}",
        headers=auth_headers,
        json={"is_active": False, "display_name": "Inactivo"},
    )
    assert patched.status_code == 200
    assert patched.json()["data"]["is_active"] is False


def test_admin_tic_is_valid_but_has_no_admin_permissions(client, auth_headers):
    created = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "tic-readonly",
            "password": "TicReadonlyPassw0rd!",
            "display_name": "TIC solo lectura",
            "roles": ["admin_tic"],
        },
    )
    assert created.status_code == 201, created.text
    login = client.post(
        "/api/v1/auth/token",
        json={"username": "tic-readonly", "password": "TicReadonlyPassw0rd!"},
    )
    assert login.status_code == 200
    tic_headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}

    # Read access is allowed; user administration is not until the permission
    # matrix is approved.
    assert client.get("/api/v1/alerts", headers=tic_headers).status_code == 200
    assert client.get("/api/v1/users", headers=tic_headers).status_code == 403


def test_admin_tic_can_read_events_but_not_create_them(client, auth_headers):
    """EVT-02 is read-only for any active role; EVT-01 still needs operator."""

    created = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "tic-events",
            "password": "TicEventsPassw0rd!",
            "display_name": "TIC eventos",
            "roles": ["admin_tic"],
        },
    )
    assert created.status_code == 201, created.text
    login = client.post(
        "/api/v1/auth/token",
        json={"username": "tic-events", "password": "TicEventsPassw0rd!"},
    )
    assert login.status_code == 200
    tic_headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}

    assert client.get("/api/v1/events", headers=tic_headers).status_code == 200
    forbidden = client.post(
        "/api/v1/events",
        headers=tic_headers,
        json={
            "event_type": "auth.login.success",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "severity": "info",
            "description": "Intento de escritura con un rol de solo lectura.",
        },
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "FORBIDDEN"


def test_logout_with_cookie_revokes_cookie_session(client, settings):
    login = client.post(
        "/api/v1/auth/token",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    assert client.cookies.get(settings.cookie_name) == token

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 200, response.text
    assert response.json()["data"]["revoked"] is True
    assert client.cookies.get(settings.cookie_name) is None
    assert client.get("/api/v1/auth/me").status_code == 401


def test_logout_with_bearer_preserves_an_independent_cookie_session(
    client, settings
):
    first_login = client.post(
        "/api/v1/auth/token",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert first_login.status_code == 200
    first_token = first_login.json()["data"]["access_token"]

    second_login = client.post(
        "/api/v1/auth/token",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert second_login.status_code == 200
    second_token = second_login.json()["data"]["access_token"]
    assert first_token != second_token
    assert client.cookies.get(settings.cookie_name) == second_token

    response = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {first_token}"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["revoked"] is True

    # The cookie belongs to another session and must remain valid.
    assert client.cookies.get(settings.cookie_name) == second_token
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {second_token}"},
    ).status_code == 200

    # Only the Bearer session used for logout is revoked.
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {first_token}"},
    ).status_code == 401


def test_logout_with_bearer_and_same_cookie_revokes_one_session(
    client, settings
):
    login = client.post(
        "/api/v1/auth/token",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    assert client.cookies.get(settings.cookie_name) == token

    response = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["revoked"] is True
    assert client.cookies.get(settings.cookie_name) is None

    # The same credential cannot authenticate again or log out successfully twice.
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 401


def test_invalid_bearer_does_not_fall_back_to_valid_cookie(client, settings):
    login = client.post(
        "/api/v1/auth/token",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    assert client.cookies.get(settings.cookie_name) == token

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401
    # The failed Bearer attempt must not destroy or replace the valid cookie.
    assert client.cookies.get(settings.cookie_name) == token
    assert client.get("/api/v1/auth/me").status_code == 200
