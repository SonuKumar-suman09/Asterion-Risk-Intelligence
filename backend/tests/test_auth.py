"""Integration tests for authentication, password hashing, JWT, and RBAC."""

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.bootstrap import ensure_admin_user
from app.core.security import create_access_token
from app.models.entities import AuditLog, User


def test_public_register_defaults_to_analyst_and_rbac_enforced(
    client: TestClient, db_session: Session
) -> None:
    """Even the first public registrant receives analyst; admin must be provisioned explicitly."""
    # 1. First public registration -> analyst (even if client tries to send role=admin)
    res_first = client.post(
        "/api/v1/auth/register",
        json={
            "email": "first_public@asterion.dev",
            "full_name": "First Public User",
            "password": "StrongPassword123!",
            "role": "admin",
        },
    )
    assert res_first.status_code == 201
    first_data = res_first.json()
    assert first_data["user"]["role"] == "analyst"
    analyst_token = first_data["access_token"]
    analyst_id = first_data["user"]["id"]

    # Password must never be stored in plain text
    db_first = db_session.scalar(
        select(User).where(User.email == "first_public@asterion.dev")
    )
    assert db_first is not None
    assert db_first.hashed_password != "StrongPassword123!"
    assert db_first.hashed_password.startswith("$2")

    # 2. Analyst cannot access admin-only endpoints or escalate own role
    assert (
        client.get(
            "/api/v1/auth/users",
            headers={"Authorization": f"Bearer {analyst_token}"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/auth/users/{analyst_id}/role",
            headers={"Authorization": f"Bearer {analyst_token}"},
            json={"role": "admin"},
        ).status_code
        == 403
    )

    # 3. Duplicate registration returns 409
    res_dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "first_public@asterion.dev",
            "full_name": "Duplicate",
            "password": "StrongPassword123!",
        },
    )
    assert res_dup.status_code == 409

    # 4. Explicit admin provisioning + login
    ensure_admin_user(
        db_session,
        email="admin@asterion.dev",
        password="AdminPassword123!",
        full_name="Explicit Admin",
    )
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@asterion.dev", "password": "AdminPassword123!"},
    )
    assert admin_login.status_code == 200
    assert admin_login.json()["user"]["role"] == "admin"
    admin_token = admin_login.json()["access_token"]

    # 5. Admin can list users and promote analyst
    res_users = client.get(
        "/api/v1/auth/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_users.status_code == 200
    assert len(res_users.json()) == 2

    res_promote = client.patch(
        f"/api/v1/auth/users/{analyst_id}/role",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role": "admin"},
    )
    assert res_promote.status_code == 200
    assert res_promote.json()["role"] == "admin"

    # 6. Audit logs recorded
    logs = db_session.scalars(select(AuditLog)).all()
    actions = {log.action for log in logs}
    assert {"user.register", "user.login", "user.role_updated"}.issubset(actions)


def test_login_me_and_token_validation(client: TestClient) -> None:
    """Verify login, profile update, and rejection of invalid/expired tokens."""
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@asterion.dev",
            "full_name": "Initial Name",
            "password": "Password123!",
        },
    )

    # Wrong password -> 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "user@asterion.dev", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid login
    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "user@asterion.dev", "password": "Password123!"},
    )
    assert good_login.status_code == 200
    token = good_login.json()["access_token"]
    user_id = good_login.json()["user"]["id"]

    # Unauthenticated /me -> 401
    assert client.get("/api/v1/auth/me").status_code == 401

    # Authenticated /me & profile update
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Initial Name"

    patch_res = client.patch(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Updated Analyst"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["full_name"] == "Updated Analyst"

    # Expired token -> 401
    expired = create_access_token(
        subject=user_id,
        role="analyst",
        expires_delta=timedelta(minutes=-5),
    )
    expired_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert expired_res.status_code == 401
