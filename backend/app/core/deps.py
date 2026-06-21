from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import (
    AuthenticationException,
    AuthorizationException,
    SuspendedAccountException,
)
from app.core.security import decode_token

bearer = HTTPBearer(auto_error=False)
limiter = Limiter(key_func=get_remote_address)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
):
    """Extract and validate the Bearer JWT, return the User ORM instance."""
    from app.models.user import User  # local import avoids circular deps at startup

    if credentials is None:
        raise AuthenticationException(detail="Authentication required.")

    try:
        payload = decode_token(credentials.credentials)
    except ValueError:
        raise AuthenticationException(
            detail="Token invalide.",
        )

    user_id: str | None = payload.get("sub")
    if not user_id:
        raise AuthenticationException(
            detail="Token invalide.",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise AuthenticationException(
            detail="Utilisateur introuvable.",
        )

    if not user.is_active:
        raise SuspendedAccountException(
            detail="Compte suspendu. Contactez l'administrateur.",
        )

    return user


async def get_team_member(current_user=Depends(get_current_user)):
    """Like get_current_user but enforces team membership (team_id is not None)."""
    if current_user.team_id is None:
        raise AuthorizationException(
            detail="Vous n'appartenez à aucune équipe.",
        )
    return current_user


async def require_admin(current_user=Depends(get_current_user)):
    """Admin-only guard — returns user if is_admin, raises 403 otherwise."""
    if not current_user.is_admin:
        raise AuthorizationException(
            detail="Accès administrateur requis.",
        )
    return current_user
