"""Explicit initial administrator provisioning (never via public signup)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.entities import User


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
    """Provision initial admin only when INITIAL_ADMIN_EMAIL & INITIAL_ADMIN_PASSWORD are set."""
    settings = get_settings()
    if not settings.initial_admin_email or not settings.initial_admin_password:
        return
    with SessionLocal() as db:
        ensure_admin_user(
            db,
            email=settings.initial_admin_email,
            password=settings.initial_admin_password,
            full_name=settings.initial_admin_full_name,
        )


if __name__ == "__main__":
    bootstrap_initial_admin_from_env()
    print("Explicit admin bootstrap check completed.")
