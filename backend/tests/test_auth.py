"""Integration tests for authentication, password hashing, JWT, and RBAC."""

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models.entities import AuditLog, User


def test_register_login_and_rbac_flow(
    client: TestClient, db_session: Session
) -> None:
    """First registered user is admin; second is analyst; RBAC enforces admin routes."""
    # 1. Register first user -> admin
    res_admin = client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@asterion.dev",
            "full_name": "Admin User",
            "password": "StrongPassword123!",
        },
    )
    assert res_admin.status_code == 201
    admin_data = res_admin.json()
    assert admin_data["user"]["role"] == "admin"
    assert "access_token" in admin_data
    admin_token = admin_data["access_token"]

    # Password must never be stored in plain text
    db_admin = db_session.scalar(
        select(User).where(User.email == "admin@asterion.dev")
    )
    assert db_admin is not None
    assert db_admin.hashed_password != "StrongPassword123!"
    assert db_admin.hashed_password.startswith("$2")

    # 2. Duplicate registration returns 409
    res_dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@asterion.dev",
            "full_name": "Duplicate",
            "password": "StrongPassword123!",
        },
    )
    assert res_dup.status_code == 409

    # 3. Register second user -> analyst
    res_analyst = client.post(
        "/api/v1/auth/register",
        json={
            "email": "analyst@asterion.dev",
            "full_name": "Risk Analyst",
            "password": "AnalystPassword123!",
        },
    )
    assert res_analyst.status_code == 201
    analyst_data = res_analyst.json()
    assert analyst_data["user"]["role"] == "analyst"
    analyst_token = analyst_data["access_token"]
    analyst_id = analyst_data["user"]["id"]

    # 4. Analyst cannot access admin-only user list
    res_forbidden = client.get(
        "/api/v1/auth/users",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert res_forbidden.status_code == 403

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
    assert {"user.register", "user.role_updated"}.issubset(actions)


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
        role="admin",
        expires_delta=timedelta(minutes=-5),
    )
    expired_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert expired_res.status_code == 401
