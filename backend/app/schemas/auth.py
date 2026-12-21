"""Pydantic schemas for authentication and user management."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

UserRole = Literal["admin", "analyst"]


class RegisterRequest(BaseModel):
    """Payload for registering a new user account."""

    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    """Payload for email/password login."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    """Payload for updating the current user's profile."""

    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    current_password: str | None = Field(default=None, min_length=1, max_length=128)
    new_password: str | None = Field(default=None, min_length=8, max_length=128)


class RoleUpdateRequest(BaseModel):
    """Admin payload for updating a user's role or active status."""

    role: UserRole | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    """Public user representation (never exposes hashed_password)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime


class AuthTokenResponse(BaseModel):
    """JWT access token and authenticated user payload."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
