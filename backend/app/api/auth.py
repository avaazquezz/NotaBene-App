from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, limiter
from app.core.exceptions import (
    AuthenticationException,
    AuthorizationException,
    ConflictException,
    ResourceNotFoundException,
    SuspendedAccountException,
    ValidationException,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


# ── Private helpers ───────────────────────────────────────────────────────────

def _refresh_expires_at() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


async def _issue_tokens(user: User, db: AsyncSession) -> tuple[str, str]:
    """Generate a fresh token pair and persist the refresh token (no commit)."""
    access = create_access_token({"sub": str(user.id)})
    refresh = create_refresh_token({"sub": str(user.id)})

    # Extract jti from the refresh JWT payload
    try:
        refresh_payload = decode_token(refresh)
    except ValueError:
        raise AuthenticationException("Failed to generate token.")
    jti: str = refresh_payload["jti"]

    db.add(RefreshToken(
        user_id=user.id,
        jti=jti,
        token=refresh,
        expires_at=_refresh_expires_at(),
    ))
    return access, refresh


async def _purge_expired_tokens(user_id, db: AsyncSession) -> None:
    """Delete all expired refresh tokens for a user (housekeeping on login)."""
    await db.execute(
        delete(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.expires_at < datetime.now(timezone.utc),
        )
    )


def _assert_token_not_expired(db_token: RefreshToken) -> None:
    expires = db_token.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        raise AuthenticationException("Token de rafraîchissement expiré.")


# ── POST /api/auth/register ───────────────────────────────────────────────────

@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=AuthResponse)
@limiter.limit("5/minute")
async def register(request: Request, body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    if not body.email or not body.password or not body.name:
        raise ValidationException("Veuillez remplir tous les champs.")

    if len(body.password) < 6:
        raise ValidationException("Mot de passe trop court (6 car. min).")

    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise ConflictException("Cet email est déjà utilisé.")

    user = User(
        email=body.email,
        name=body.name,
        role=body.role or "Chercheur",
        lab=body.lab,
        hashed_password=hash_password(body.password),
    )
    db.add(user)
    await db.flush()  # populate user.id without committing

    access, refresh = await _issue_tokens(user, db)
    await db.commit()
    await db.refresh(user)

    return AuthResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserResponse.model_validate(user),
    )


# ── POST /api/auth/login ──────────────────────────────────────────────────────

@router.post("/login", response_model=AuthResponse)
@limiter.limit("5/minute")
async def login(request: Request, body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    # Prevent user enumeration: same error for "user not found" AND "wrong password"
    if not user or not verify_password(body.password, user.hashed_password):
        raise AuthenticationException("Email ou mot de passe incorrect.")

    if not user.is_active:
        raise SuspendedAccountException("Votre compte a été suspendu. Contactez un administrateur.")

    await _purge_expired_tokens(user.id, db)
    access, refresh = await _issue_tokens(user, db)
    await db.commit()

    return AuthResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserResponse.model_validate(user),
    )


# ── POST /api/auth/refresh ────────────────────────────────────────────────────

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token == body.refresh_token)
    )
    db_token = result.scalar_one_or_none()

    if not db_token:
        raise AuthenticationException("Token de rafraîchissement invalide.")

    _assert_token_not_expired(db_token)

    # Rotation: delete old token before issuing new one
    user_id = db_token.user_id
    await db.delete(db_token)

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise AuthenticationException("Utilisateur introuvable.")

    access, refresh = await _issue_tokens(user, db)
    await db.commit()

    return TokenResponse(access_token=access, refresh_token=refresh)


# ── POST /api/auth/logout ─────────────────────────────────────────────────────

@router.post("/logout")
async def logout(body: LogoutRequest, db: AsyncSession = Depends(get_db)):
    await db.execute(
        delete(RefreshToken).where(RefreshToken.token == body.refresh_token)
    )
    await db.commit()
    return {"message": "ok"}


# ── GET /api/auth/me ──────────────────────────────────────────────────────────

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


# ── PATCH /api/auth/me ────────────────────────────────────────────────────────

@router.patch("/me", response_model=UserResponse)
async def update_me(
    body: UpdateProfileRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if body.name is not None:
        current_user.name = body.name
    if body.role is not None:
        current_user.role = body.role
    if body.lab is not None:
        current_user.lab = body.lab

    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)

    return UserResponse.model_validate(current_user)
