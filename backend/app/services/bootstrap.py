import logging

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.user import User

logger = logging.getLogger(__name__)


async def bootstrap_admins() -> None:
    """Create platform admin accounts from ADMIN_EMAILS/ADMIN_PASSWORDS env vars.

    - If the account doesn't exist → created with is_admin=True.
    - If it already exists but isn't admin → promoted (password unchanged).
    - If it already exists and is admin → no-op.

    Called once from the FastAPI lifespan on every startup; safe to run repeatedly.
    """
    if not settings.ADMIN_EMAILS:
        return

    emails = [e.strip() for e in settings.ADMIN_EMAILS.split(",") if e.strip()]
    passwords = [p.strip() for p in settings.ADMIN_PASSWORDS.split(",") if p.strip()]

    if len(emails) != len(passwords):
        logger.error(
            "bootstrap_admins: ADMIN_EMAILS has %d entries but ADMIN_PASSWORDS has %d — skipping",
            len(emails),
            len(passwords),
        )
        return

    async with AsyncSessionLocal() as db:
        for email, password in zip(emails, passwords):
            result = await db.execute(select(User).where(User.email == email))
            user = result.scalar_one_or_none()

            if user is None:
                db.add(
                    User(
                        email=email,
                        name=email.split("@")[0],
                        hashed_password=hash_password(password),
                        is_admin=True,
                        is_active=True,
                    )
                )
                logger.info("bootstrap_admins: created admin account <%s>", email)
            elif not user.is_admin:
                user.is_admin = True
                logger.info("bootstrap_admins: promoted existing user <%s> to admin", email)
            else:
                logger.debug("bootstrap_admins: <%s> already admin — skipped", email)

        await db.commit()
