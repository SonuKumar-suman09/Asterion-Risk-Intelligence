"""Explicit initial administrator provisioning (never via public signup)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.core.seed_demo import ensure_demo_workspace
from app.models.entities import User
from app.services.model_registry import sync_manifest_to_db


def ensure_admin_user(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str = "Asterion Administrator",
) -> User:
    """Create an explicit administrator account if it does not already exist."""
    normalized = email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized))
    if existing is not None:
        return existing

    admin = User(
        email=normalized,
        full_name=full_name.strip(),
        hashed_password=hash_password(password),
        role="admin",
        is_active=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def bootstrap_initial_admin_from_env() -> None:
    """Provision initial admin (if configured) and seed demo workspace in production."""
    settings = get_settings()
    has_admin_env = bool(settings.initial_admin_email and settings.initial_admin_password)
    if not has_admin_env and settings.environment != "production":
        return
    with SessionLocal() as db:
        if has_admin_env:
            ensure_admin_user(
                db,
                email=settings.initial_admin_email,  # type: ignore[arg-type]
                password=settings.initial_admin_password,  # type: ignore[arg-type]
                full_name=settings.initial_admin_full_name,
            )
        if settings.environment == "production":
            sync_manifest_to_db(db)
            ensure_demo_workspace(db)


if __name__ == "__main__":
    bootstrap_initial_admin_from_env()
    with SessionLocal() as _db:
        sync_manifest_to_db(_db)
        ensure_demo_workspace(_db)
    print("Explicit admin & demo workspace bootstrap check completed.")
