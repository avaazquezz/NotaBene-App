from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


# ── Requests ──────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    role: str = "Chercheur"
    lab: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class UpdateProfileRequest(BaseModel):
    name: str | None = None
    role: str | None = None
    lab: str | None = None


# ── Responses ─────────────────────────────────────────────────────────────────

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    name: str
    role: str
    lab: str | None
    team_id: uuid.UUID | None
    created_at: datetime
    is_admin: bool = False


class AuthResponse(BaseModel):
    """Returned by /register and /login."""
    access_token: str
    refresh_token: str
    user: UserResponse


class TokenResponse(BaseModel):
    """Returned by /refresh."""
    access_token: str
    refresh_token: str
