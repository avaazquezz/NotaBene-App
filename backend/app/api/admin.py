"""
Admin Panel API — superadmin-only routes for platform management.

Routes (all require admin):
  GET    /api/admin/stats
  GET    /api/admin/users
  GET    /api/admin/users/{id}
  PATCH  /api/admin/users/{id}
  DELETE /api/admin/users/{id}
  POST   /api/admin/users/{id}/force-logout
  POST   /api/admin/users/{id}/impersonate
  GET    /api/admin/teams
  GET    /api/admin/teams/{id}
  PATCH  /api/admin/teams/{id}
  DELETE /api/admin/teams/{id}
  POST   /api/admin/teams/{id}/regenerate-code
  POST   /api/admin/teams/{id}/add-user
  GET    /api/admin/system
  POST   /api/admin/system/trigger-alert-engine
  GET    /api/admin/system/storage-breakdown
  GET    /api/admin/announcements
  POST   /api/admin/announcements
  PATCH  /api/admin/announcements/{id}
  DELETE /api/admin/announcements/{id}
  GET    /api/announcements/active  (public, auth required, non-admin)
  GET    /api/admin/audit-log
"""

import asyncio
import math
import logging
import random
import string
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import and_, delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, require_admin
from app.core.exceptions import (
    AuthorizationException,
    ConflictException,
    ResourceNotFoundException,
    ValidationException,
)
from app.core.security import create_access_token
from app.models.admin_audit_log import AdminAuditLog
from app.models.alert import Alert
from app.models.animal import Animal
from app.models.experiment import Experiment
from app.models.inventory import Inventory
from app.models.refresh_token import RefreshToken
from app.models.system_announcement import SystemAnnouncement
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
from app.schemas.admin import (
    AdminStats,
    AdminStatsAnimals,
    AdminStatsExperiments,
    AdminStatsInventory,
    AdminStatsStorage,
    AdminStatsTeams,
    AdminStatsUsers,
    AdminTeamDetail,
    AdminTeamOut,
    AdminTeamPaginated,
    AdminTeamUpdate,
    AdminUserDetail,
    AdminUserOut,
    AdminUserPaginated,
    AdminUserUpdate,
    AdminAddUserToTeam,
    AnnouncementCreate,
    AnnouncementOut,
    AnnouncementPaginated,
    AnnouncementUpdate,
    AuditLogOut,
    AuditLogPaginated,
    AlertEngineInfo,
    ImpersonateResponse,
    RegenerateCodeResponse,
    ServiceHealth,
    ServiceStatus,
    StorageBreakdown,
    SystemHealth,
    TeamStorageInfo,
    WeekCount,
)
from app.services.ws_manager import ws_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["admin"])


# ══════════════════════════════════════════════════════════════════════════════
# Helper: audit log (fire-and-forget)
# ══════════════════════════════════════════════════════════════════════════════

async def _write_audit_log(
    db: AsyncSession,
    admin: User,
    action: str,
    target_type: str | None = None,
    target_id: uuid.UUID | None = None,
    detail: dict | None = None,
    ip_address: str | None = None,
) -> None:
    """Write an audit-log entry — never blocks the HTTP response."""
    try:
        entry = AdminAuditLog(
            admin_id=admin.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
            ip_address=ip_address,
        )
        db.add(entry)
        await db.commit()
    except Exception:
        logger.warning("Failed to write audit log for action=%s admin=%s", action, admin.id, exc_info=True)


# ══════════════════════════════════════════════════════════════════════════════
# Platform stats
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/stats", response_model=AdminStats)
async def get_platform_stats(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminStats:
    """Aggregated cross-team platform KPIs."""
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(weeks=1)
    month_ago = now - timedelta(days=30)

    # ── Users ─────────────────────────────────────────────────────────────────
    user_total = await db.scalar(select(func.count()).select_from(User)) or 0
    user_active = await db.scalar(
        select(func.count()).where(User.is_active.is_(True))
    ) or 0
    user_suspended = await db.scalar(
        select(func.count()).where(User.is_active.is_(False))
    ) or 0
    user_admins = await db.scalar(
        select(func.count()).where(User.is_admin.is_(True))
    ) or 0
    user_new_week = await db.scalar(
        select(func.count()).where(User.created_at >= week_ago)
    ) or 0
    user_new_month = await db.scalar(
        select(func.count()).where(User.created_at >= month_ago)
    ) or 0

    users = AdminStatsUsers(
        total=user_total,
        active=user_active,
        suspended=user_suspended,
        admins=user_admins,
        new_this_week=user_new_week,
        new_this_month=user_new_month,
    )

    # ── Teams ─────────────────────────────────────────────────────────────────
    team_total = await db.scalar(select(func.count()).select_from(Team)) or 0
    team_active = await db.scalar(
        select(func.count()).where(Team.is_active.is_(True))
    ) or 0
    team_free = await db.scalar(
        select(func.count()).where(Team.plan == "free")
    ) or 0
    team_pro = await db.scalar(
        select(func.count()).where(Team.plan == "pro")
    ) or 0
    team_enterprise = await db.scalar(
        select(func.count()).where(Team.plan == "enterprise")
    ) or 0

    teams = AdminStatsTeams(
        total=team_total,
        active=team_active,
        free=team_free,
        pro=team_pro,
        enterprise=team_enterprise,
    )

    # ── Experiments ──────────────────────────────────────────────────────────
    exp_total = await db.scalar(select(func.count()).select_from(Experiment)) or 0
    exp_week = await db.scalar(
        select(func.count()).where(Experiment.created_at >= week_ago)
    ) or 0

    experiments = AdminStatsExperiments(total=exp_total, created_this_week=exp_week)

    # ── Animals ───────────────────────────────────────────────────────────────
    anim_total = await db.scalar(select(func.count()).select_from(Animal)) or 0
    anim_alive = await db.scalar(
        select(func.count()).where(Animal.status == "Vivant")
    ) or 0

    animals = AdminStatsAnimals(total=anim_total, alive=anim_alive)

    # ── Inventory ─────────────────────────────────────────────────────────────
    inv_total = await db.scalar(select(func.count()).select_from(Inventory)) or 0
    inv_low = await db.scalar(
        select(func.count()).where(Inventory.quantity <= Inventory.threshold)
    ) or 0

    inventory = AdminStatsInventory(total_items=inv_total, low_stock=inv_low)

    # ── Storage (MinIO) ───────────────────────────────────────────────────────
    storage = await _compute_storage(db)

    # ── Active sessions ───────────────────────────────────────────────────────
    active_sessions = await db.scalar(
        select(func.count()).select_from(RefreshToken)
    ) or 0

    # ── Alerts unresolved ─────────────────────────────────────────────────────
    alerts_unresolved = await db.scalar(
        select(func.count()).where(Alert.resolved.is_(False))
    ) or 0

    # ── Registrations by week (last 8 weeks) ──────────────────────────────────
    registrations_by_week = await _weekly_counts(db, User.created_at, "users", 8)

    # ── Experiments by week (last 8 weeks) ────────────────────────────────────
    experiments_by_week = await _weekly_counts(db, Experiment.created_at, "experiments", 8)

    return AdminStats(
        users=users,
        teams=teams,
        experiments=experiments,
        animals=animals,
        inventory=inventory,
        storage=storage,
        active_sessions=active_sessions,
        alerts_unresolved=alerts_unresolved,
        registrations_by_week=registrations_by_week,
        experiments_by_week=experiments_by_week,
    )


async def _compute_storage(db: AsyncSession) -> AdminStatsStorage:
    """Compute storage stats from MinIO, falling back to 0 on error."""
    by_team: list[TeamStorageInfo] = []
    total_gb = 0.0
    try:
        from app.services.minio_service import MinIOService
        ms = MinIOService()

        def _list() -> list[tuple[str, int]]:
            return [
                (obj.object_name or "", obj.size or 0)
                for obj in ms.client.list_objects(settings.MINIO_BUCKET, recursive=True)
            ]

        raw_objects = await asyncio.to_thread(_list)
        team_bytes: dict[str, int] = {}
        for key, size in raw_objects:
            # MinIO keys are: {team_id}/...
            team_id_str = key.split("/", 1)[0]
            try:
                uuid.UUID(team_id_str)
            except ValueError:
                continue  # skip non-team-prefixed objects
            team_bytes[team_id_str] = team_bytes.get(team_id_str, 0) + size

        # Resolve team names
        for tid_str, b in team_bytes.items():
            team = await db.get(Team, uuid.UUID(tid_str))
            name = team.name if team else tid_str
            gb = round(b / (1024 * 1024 * 1024), 2)
            total_gb += gb
            by_team.append(TeamStorageInfo(team_name=name, gb=gb))

        total_gb = round(total_gb, 2)
    except Exception:
        logger.warning("Storage stats computation failed", exc_info=True)

    return AdminStatsStorage(total_gb=total_gb, by_team=by_team)


async def _weekly_counts(
    db: AsyncSession, date_column, table_name: str, weeks: int = 8
) -> list[WeekCount]:
    """Return week-bucketed counts for the last N weeks using raw SQL."""
    result = await db.execute(
        text(f"""
            SELECT
                to_char(date_trunc('week', {table_name}.created_at), 'IYYY-"W"IW') AS week,
                COUNT(*)::int AS count
            FROM {table_name}
            WHERE {table_name}.created_at >= NOW() - INTERVAL '{weeks} weeks'
            GROUP BY 1
            ORDER BY 1
        """)
    )
    return [WeekCount(week=row.week, count=row.count) for row in result.all()]


# ══════════════════════════════════════════════════════════════════════════════
# User management
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/users", response_model=AdminUserPaginated)
async def list_users(
    request: Request,
    search: str | None = Query(None),
    is_active: bool | None = Query(None),
    is_admin: bool | None = Query(None),
    has_team: bool | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminUserPaginated:
    """Paginated user list with optional filters."""
    query = select(User)

    if search:
        search_term = f"%{search}%"
        query = query.where(
            (User.name.ilike(search_term)) | (User.email.ilike(search_term))
        )
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    if is_admin is not None:
        query = query.where(User.is_admin == is_admin)
    if has_team is True:
        query = query.where(User.team_id.isnot(None))
    elif has_team is False:
        query = query.where(User.team_id.is_(None))

    # Count
    count_sub = query.subquery()
    total = await db.scalar(select(func.count()).select_from(count_sub)) or 0

    # Paginate
    skip = (page - 1) * limit
    result = await db.execute(
        query.order_by(User.created_at.desc()).offset(skip).limit(limit)
    )
    users = list(result.scalars().all())

    return AdminUserPaginated(
        items=[AdminUserOut.model_validate(u) for u in users],
        total=total,
        page=page,
        pages=max(1, math.ceil(total / limit)),
        limit=limit,
    )


@router.get("/users/{user_id}", response_model=AdminUserDetail)
async def get_user_detail(
    request: Request,
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminUserDetail:
    """Detailed user view with team info and stats."""
    user = await db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundException("Utilisateur introuvable.")

    team_name: str | None = None
    team_plan: str | None = None
    if user.team_id:
        team = await db.get(Team, user.team_id)
        if team:
            team_name = team.name
            team_plan = team.plan

    exp_count = await db.scalar(
        select(func.count()).where(Experiment.created_by == user_id)
    ) or 0
    anim_count = await db.scalar(
        select(func.count()).where(Animal.created_by == user_id)
    ) or 0
    inv_count = await db.scalar(
        select(func.count()).where(Inventory.created_by == user_id)
    ) or 0

    return AdminUserDetail(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
        lab=user.lab,
        team_id=user.team_id,
        is_admin=user.is_admin,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
        team_name=team_name,
        team_plan=team_plan,
        experiments_count=exp_count,
        animals_count=anim_count,
        inventory_items_count=inv_count,
    )


@router.patch("/users/{user_id}", response_model=AdminUserOut)
async def update_user(
    request: Request,
    user_id: uuid.UUID,
    body: AdminUserUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminUserOut:
    """Admin-only user edit. Deactivating a user clears their refresh tokens."""
    user = await db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundException("Utilisateur introuvable.")

    update_data = body.model_dump(exclude_unset=True)
    if not update_data:
        raise ValidationException("Aucun champ à modifier.")

    # If deactivating, clear all refresh tokens
    if update_data.get("is_active") is False:
        await db.execute(
            delete(RefreshToken).where(RefreshToken.user_id == user_id)
        )

    for key, value in update_data.items():
        setattr(user, key, value)
    db.add(user)
    await db.commit()
    await db.refresh(user)

    await _write_audit_log(
        db, admin, "update_user", "user", user_id,
        detail=update_data,
        ip_address=request.client.host if request.client else None,
    )

    return AdminUserOut.model_validate(user)


@router.delete("/users/{user_id}")
async def delete_user(
    request: Request,
    user_id: uuid.UUID,
    confirm: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Delete a user. Pass ?confirm=true to execute GDPR wipe; without it, returns a preview."""
    user = await db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundException("Utilisateur introuvable.")

    if user.id == admin.id:
        raise ValidationException("Impossible de supprimer votre propre compte via l'admin panel.")

    if not confirm:
        # Preview: count associated data
        exp_count = await db.scalar(
            select(func.count()).where(Experiment.created_by == user_id)
        ) or 0
        anim_count = await db.scalar(
            select(func.count()).where(Animal.created_by == user_id)
        ) or 0
        inv_count = await db.scalar(
            select(func.count()).where(Inventory.created_by == user_id)
        ) or 0
        alert_count = await db.scalar(
            select(func.count()).where(Alert.created_by == user_id)
        ) or 0
        token_count = await db.scalar(
            select(func.count()).where(RefreshToken.user_id == user_id)
        ) or 0

        return {
            "preview": True,
            "user": AdminUserOut.model_validate(user).model_dump(mode="json"),
            "data_to_delete": {
                "experiments": exp_count,
                "animals": anim_count,
                "inventory_items": inv_count,
                "alerts": alert_count,
                "refresh_tokens": token_count,
            },
        }

    # GDPR wipe: delete all personal data
    await db.execute(delete(RefreshToken).where(RefreshToken.user_id == user_id))
    await db.execute(delete(Alert).where(Alert.created_by == user_id))
    # Set created_by to NULL for team-owned records
    await db.execute(
        text("UPDATE inventory SET created_by = NULL WHERE created_by = :uid"),
        {"uid": user_id},
    )
    await db.execute(
        text("UPDATE experiments SET created_by = NULL WHERE created_by = :uid"),
        {"uid": user_id},
    )
    await db.execute(
        text("UPDATE animals SET created_by = NULL WHERE created_by = :uid"),
        {"uid": user_id},
    )
    # Remove from team_members
    await db.execute(delete(TeamMember).where(TeamMember.user_id == user_id))

    await _write_audit_log(
        db, admin, "gdpr_delete_user", "user", user_id,
        detail={"email": user.email, "name": user.name},
        ip_address=request.client.host if request.client else None,
    )

    await db.delete(user)
    await db.commit()

    return {"detail": "Utilisateur supprimé (GDPR).", "user_id": str(user_id)}


@router.post("/users/{user_id}/force-logout")
async def force_logout_user(
    request: Request,
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Invalidate all refresh tokens for the given user."""
    user = await db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundException("Utilisateur introuvable.")

    result = await db.execute(
        delete(RefreshToken).where(RefreshToken.user_id == user_id)
    )
    await db.commit()

    deleted_count = result.rowcount

    await _write_audit_log(
        db, admin, "force_logout", "user", user_id,
        detail={"tokens_deleted": deleted_count},
        ip_address=request.client.host if request.client else None,
    )

    return {"detail": f"Session terminée ({deleted_count} token(s) supprimé(s))."}


@router.post("/users/{user_id}/impersonate", response_model=ImpersonateResponse)
async def impersonate_user(
    request: Request,
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ImpersonateResponse:
    """Generate a short-lived (15 min) token to impersonate a user."""
    user = await db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundException("Utilisateur introuvable.")

    if not user.is_active:
        raise ValidationException("Impossible d'usurper un compte suspendu.")

    token = create_access_token({
        "sub": str(user.id),
        "impersonated_by": str(admin.id),
        "exp": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat(),
    })

    await _write_audit_log(
        db, admin, "impersonate", "user", user_id,
        ip_address=request.client.host if request.client else None,
    )

    return ImpersonateResponse(
        access_token=token,
        user=AdminUserOut.model_validate(user),
    )


# ══════════════════════════════════════════════════════════════════════════════
# Team management
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/teams", response_model=AdminTeamPaginated)
async def list_teams(
    request: Request,
    search: str | None = Query(None),
    plan: str | None = Query(None),
    is_active: bool | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminTeamPaginated:
    """Paginated team list with optional filters."""
    query = select(Team)

    if search:
        query = query.where(Team.name.ilike(f"%{search}%"))
    if plan:
        query = query.where(Team.plan == plan)
    if is_active is not None:
        query = query.where(Team.is_active == is_active)

    count_sub = query.subquery()
    total = await db.scalar(select(func.count()).select_from(count_sub)) or 0

    skip = (page - 1) * limit
    result = await db.execute(
        query.order_by(Team.created_at.desc()).offset(skip).limit(limit)
    )
    teams = list(result.scalars().all())

    items: list[AdminTeamOut] = []
    for t in teams:
        mc = await db.scalar(
            select(func.count()).where(TeamMember.team_id == t.id)
        ) or 0
        items.append(AdminTeamOut(
            id=t.id, name=t.name, invite_code=t.invite_code,
            created_by=t.created_by, plan=t.plan, is_active=t.is_active,
            created_at=t.created_at, last_activity_at=t.last_activity_at,
            member_count=mc,
        ))

    return AdminTeamPaginated(
        items=items, total=total, page=page,
        pages=max(1, math.ceil(total / limit)), limit=limit,
    )


@router.get("/teams/{team_id}", response_model=AdminTeamDetail)
async def get_team_detail(
    request: Request,
    team_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminTeamDetail:
    """Detailed team view with members and stats."""
    team = await db.get(Team, team_id)
    if team is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    # Members
    result = await db.execute(
        select(User).join(TeamMember, TeamMember.user_id == User.id)
        .where(TeamMember.team_id == team_id)
    )
    members = [AdminUserOut.model_validate(u) for u in result.scalars().all()]

    exp_count = await db.scalar(
        select(func.count()).where(Experiment.team_id == team_id)
    ) or 0
    anim_count = await db.scalar(
        select(func.count()).where(Animal.team_id == team_id)
    ) or 0
    inv_count = await db.scalar(
        select(func.count()).where(Inventory.team_id == team_id)
    ) or 0

    return AdminTeamDetail(
        id=team.id, name=team.name, invite_code=team.invite_code,
        created_by=team.created_by, access_grants=team.access_grants or {},
        plan=team.plan, is_active=team.is_active,
        last_activity_at=team.last_activity_at, created_at=team.created_at,
        members=members, experiment_count=exp_count, animal_count=anim_count,
        inventory_item_count=inv_count,
    )


@router.patch("/teams/{team_id}", response_model=AdminTeamOut)
async def update_team(
    request: Request,
    team_id: uuid.UUID,
    body: AdminTeamUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AdminTeamOut:
    """Admin-only team edit. Deactivating clears refresh tokens of all members."""
    team = await db.get(Team, team_id)
    if team is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    update_data = body.model_dump(exclude_unset=True)
    if not update_data:
        raise ValidationException("Aucun champ à modifier.")

    # If deactivating, clear refresh tokens of all team members
    if update_data.get("is_active") is False:
        member_ids = await db.execute(
            select(TeamMember.user_id).where(TeamMember.team_id == team_id)
        )
        mids = [row[0] for row in member_ids.all()]
        if mids:
            await db.execute(
                delete(RefreshToken).where(RefreshToken.user_id.in_(mids))
            )

    for key, value in update_data.items():
        setattr(team, key, value)
    db.add(team)
    await db.commit()
    await db.refresh(team)

    await _write_audit_log(
        db, admin, "update_team", "team", team_id,
        detail=update_data,
        ip_address=request.client.host if request.client else None,
    )

    mc = await db.scalar(
        select(func.count()).where(TeamMember.team_id == team_id)
    ) or 0

    return AdminTeamOut(
        id=team.id, name=team.name, invite_code=team.invite_code,
        created_by=team.created_by, plan=team.plan, is_active=team.is_active,
        created_at=team.created_at, last_activity_at=team.last_activity_at,
        member_count=mc,
    )


@router.delete("/teams/{team_id}")
async def delete_team_admin(
    request: Request,
    team_id: uuid.UUID,
    confirm: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Delete a team. ?confirm=true executes cascade delete."""
    team = await db.get(Team, team_id)
    if team is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    if not confirm:
        member_count = await db.scalar(
            select(func.count()).where(TeamMember.team_id == team_id)
        ) or 0
        exp_count = await db.scalar(
            select(func.count()).where(Experiment.team_id == team_id)
        ) or 0
        anim_count = await db.scalar(
            select(func.count()).where(Animal.team_id == team_id)
        ) or 0
        inv_count = await db.scalar(
            select(func.count()).where(Inventory.team_id == team_id)
        ) or 0

        return {
            "preview": True,
            "team": {
                "id": str(team.id),
                "name": team.name,
                "plan": team.plan,
            },
            "data_to_delete": {
                "members": member_count,
                "experiments": exp_count,
                "animals": anim_count,
                "inventory_items": inv_count,
            },
        }

    # Cascade delete
    # Set created_by to NULL first to avoid FK issues
    await db.execute(
        text("UPDATE inventory SET created_by = NULL WHERE team_id = :tid"),
        {"tid": team_id},
    )
    await db.execute(
        text("UPDATE experiments SET created_by = NULL WHERE team_id = :tid"),
        {"tid": team_id},
    )
    await db.execute(
        text("UPDATE animals SET created_by = NULL WHERE team_id = :tid"),
        {"tid": team_id},
    )
    # Clear users' team_id
    await db.execute(
        text("UPDATE users SET team_id = NULL WHERE team_id = :tid"),
        {"tid": team_id},
    )
    # Delete refresh_tokens for all members
    await db.execute(
        text("DELETE FROM refresh_tokens USING team_members WHERE refresh_tokens.user_id = team_members.user_id AND team_members.team_id = :tid"),
        {"tid": team_id},
    )
    # Delete team_members
    await db.execute(delete(TeamMember).where(TeamMember.team_id == team_id))

    await _write_audit_log(
        db, admin, "gdpr_delete_team", "team", team_id,
        detail={"name": team.name, "plan": team.plan},
        ip_address=request.client.host if request.client else None,
    )

    await db.delete(team)
    await db.commit()

    return {"detail": "Équipe supprimée.", "team_id": str(team_id)}


@router.post("/teams/{team_id}/regenerate-code", response_model=RegenerateCodeResponse)
async def regenerate_invite_code(
    request: Request,
    team_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> RegenerateCodeResponse:
    """Regenerate the team's invite code (6 random alphanum)."""
    team = await db.get(Team, team_id)
    if team is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    chars = string.ascii_uppercase + string.digits
    new_code = ''.join(random.choices(chars, k=6))
    # Ensure uniqueness
    existing = await db.scalar(
        select(func.count()).where(Team.invite_code == new_code)
    )
    while existing:
        new_code = ''.join(random.choices(chars, k=6))
        existing = await db.scalar(
            select(func.count()).where(Team.invite_code == new_code)
        )

    old_code = team.invite_code
    team.invite_code = new_code
    db.add(team)
    await db.commit()
    await db.refresh(team)

    await _write_audit_log(
        db, admin, "regenerate_invite_code", "team", team_id,
        detail={"old_code": old_code, "new_code": new_code},
        ip_address=request.client.host if request.client else None,
    )

    return RegenerateCodeResponse(invite_code=new_code)


@router.post("/teams/{team_id}/add-user")
async def add_user_to_team(
    request: Request,
    team_id: uuid.UUID,
    body: AdminAddUserToTeam,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Admin adds any user to a team."""
    team = await db.get(Team, team_id)
    if team is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    if body.user_id:
        user = await db.get(User, body.user_id)
    elif body.email:
        user = await db.scalar(select(User).where(User.email == body.email))
    else:
        raise ValidationException("Provide user_id or email.")
    if user is None:
        raise ResourceNotFoundException("Utilisateur introuvable.")

    if user.team_id is not None:
        raise ConflictException("L'utilisateur fait déjà partie d'une équipe.")

    # Check not already a member
    existing = await db.scalar(
        select(func.count()).where(
            and_(TeamMember.team_id == team_id, TeamMember.user_id == user.id)
        )
    )
    if existing:
        raise ConflictException("L'utilisateur est déjà membre de cette équipe.")

    member = TeamMember(
        team_id=team_id,
        user_id=body.user_id,
        permissions={
            "experiments": True,
            "inventory": True,
            "animals": True,
            "protocols": True,
            "alerts": True,
        },
    )
    db.add(member)
    user.team_id = team_id
    db.add(user)
    await db.commit()

    await _write_audit_log(
        db, admin, "add_user_to_team", "team", team_id,
        detail={"user_id": str(user.id), "user_name": user.name},
        ip_address=request.client.host if request.client else None,
    )

    return {"detail": f"{user.name} ajouté à l'équipe {team.name}."}


# ══════════════════════════════════════════════════════════════════════════════
# System health
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/system", response_model=SystemHealth)
async def get_system_health(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> SystemHealth:
    """Platform health check: all services with latency measurements."""
    import time

    # ── Postgres ──────────────────────────────────────────────────────────────
    try:
        t0 = time.perf_counter()
        await db.execute(text("SELECT 1"))
        pg_latency = round((time.perf_counter() - t0) * 1000, 2)
        pg = ServiceStatus(status="ok", latency_ms=pg_latency)
    except Exception as exc:
        pg = ServiceStatus(status="error", message=str(exc)[:200])

    # ── Redis ─────────────────────────────────────────────────────────────────
    try:
        import redis.asyncio as aioredis
        t0 = time.perf_counter()
        r = aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.close()
        redis_latency = round((time.perf_counter() - t0) * 1000, 2)
        rd = ServiceStatus(status="ok", latency_ms=redis_latency)
    except Exception as exc:
        rd = ServiceStatus(status="error", message=str(exc)[:200])

    # ── MinIO ─────────────────────────────────────────────────────────────────
    try:
        from app.services.minio_service import MinIOService
        ms = MinIOService()
        t0 = time.perf_counter()
        exists = await asyncio.to_thread(ms.client.bucket_exists, settings.MINIO_BUCKET)
        minio_latency = round((time.perf_counter() - t0) * 1000, 2)
        if exists:
            mn = ServiceStatus(status="ok", latency_ms=minio_latency)
        else:
            mn = ServiceStatus(status="error", latency_ms=minio_latency,
                               message=f"Bucket '{settings.MINIO_BUCKET}' not found")
    except Exception as exc:
        mn = ServiceStatus(status="error", message=str(exc)[:200])

    # ── API (self) ────────────────────────────────────────────────────────────
    api_svc = ServiceStatus(status="ok", latency_ms=0.0, message="Self-reporting")

    # ── Frontend — TCP reachability check (httpx fails Docker async DNS) ────────
    try:
        frontend_host = getattr(settings, "FRONTEND_HOST", "notabene_frontend")
        frontend_port = int(getattr(settings, "FRONTEND_PORT", 3000))
        t0 = time.perf_counter()
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(frontend_host, frontend_port),
            timeout=3.0,
        )
        writer.close()
        await writer.wait_closed()
        fe_latency = round((time.perf_counter() - t0) * 1000, 2)
        fe = ServiceStatus(status="ok", latency_ms=fe_latency)
    except Exception as exc:
        fe = ServiceStatus(status="error", message=str(exc)[:200])

    services = ServiceHealth(postgres=pg, redis=rd, minio=mn, api=api_svc, frontend=fe)

    # ── Alert Engine ──────────────────────────────────────────────────────────
    from app.services import alert_engine as ae
    is_running = ae._scheduler is not None and ae._scheduler.running
    engine_info = AlertEngineInfo(
        running=is_running,
        last_run_at=ae.last_run_at,
        last_run_error=ae.last_run_error,
        last_run_alerts_created=ae.last_run_alerts_created,
        status="running" if is_running else ("error" if ae.last_run_error else "stopped"),
    )

    # ── WS + Refresh tokens ───────────────────────────────────────────────────
    ws_total = ws_manager.total_connections
    rt_count = await db.scalar(select(func.count()).select_from(RefreshToken)) or 0

    # ── Sentry ────────────────────────────────────────────────────────────────
    sentry_configured = bool(settings.SENTRY_DSN)
    sentry_recent: list[dict] | None = [] if sentry_configured else None

    return SystemHealth(
        services=services,
        alert_engine=engine_info,
        ws_connections=ws_total,
        refresh_tokens_count=rt_count,
        sentry_dsn_configured=sentry_configured,
        sentry_recent_errors=sentry_recent,
    )


@router.post("/system/trigger-alert-engine", status_code=status.HTTP_202_ACCEPTED)
async def trigger_alert_engine(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Manually execute a full alert-engine run."""
    from app.services.alert_engine import run_all_checks
    await run_all_checks()
    return {"status": "triggered"}


@router.get("/system/storage-breakdown", response_model=list[StorageBreakdown])
async def get_storage_breakdown(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> list[StorageBreakdown]:
    """Per-team storage usage from MinIO."""
    breakdown: list[StorageBreakdown] = []
    try:
        from app.services.minio_service import MinIOService
        ms = MinIOService()

        def _list() -> list[tuple[str, int]]:
            return [
                (obj.object_name or "", obj.size or 0)
                for obj in ms.client.list_objects(settings.MINIO_BUCKET, recursive=True)
            ]

        raw_objects = await asyncio.to_thread(_list)

        team_data: dict[str, dict] = {}
        for key, size in raw_objects:
            team_id_str = key.split("/", 1)[0]
            try:
                uuid.UUID(team_id_str)
            except ValueError:
                continue

            if team_id_str not in team_data:
                team_data[team_id_str] = {"bytes": 0, "file_count": 0}
            team_data[team_id_str]["bytes"] += size
            team_data[team_id_str]["file_count"] += 1

        for tid_str, data in team_data.items():
            team = await db.get(Team, uuid.UUID(tid_str))
            name = team.name if team else tid_str
            gb = round(data["bytes"] / (1024 * 1024 * 1024), 2)
            breakdown.append(StorageBreakdown(
                team_id=uuid.UUID(tid_str),
                team_name=name,
                gb_used=gb,
                file_count=data["file_count"],
            ))

        breakdown.sort(key=lambda x: x.gb_used, reverse=True)
    except Exception:
        logger.warning("Storage breakdown computation failed", exc_info=True)

    return breakdown


# ══════════════════════════════════════════════════════════════════════════════
# Announcements (admin)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/announcements", response_model=AnnouncementPaginated)
async def list_announcements(
    request: Request,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AnnouncementPaginated:
    """List all announcements (admin view)."""
    query = select(SystemAnnouncement)
    count_sub = query.subquery()
    total = await db.scalar(select(func.count()).select_from(count_sub)) or 0

    skip = (page - 1) * limit
    result = await db.execute(
        query.order_by(SystemAnnouncement.created_at.desc()).offset(skip).limit(limit)
    )
    items = list(result.scalars().all())

    return AnnouncementPaginated(
        items=[AnnouncementOut.model_validate(a) for a in items],
        total=total, page=page,
        pages=max(1, math.ceil(total / limit)), limit=limit,
    )


@router.post("/announcements", response_model=AnnouncementOut, status_code=status.HTTP_201_CREATED)
async def create_announcement(
    request: Request,
    body: AnnouncementCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AnnouncementOut:
    """Create a system-wide or team-targeted announcement. Broadcast via WS."""
    ann = SystemAnnouncement(
        title=body.title,
        message=body.message,
        level=body.level,
        target_teams=body.target_teams,
        is_active=body.is_active,
        expires_at=body.expires_at,
        created_by=admin.id,
    )
    db.add(ann)
    await db.commit()
    await db.refresh(ann)

    # Broadcast to affected teams
    if ann.target_teams:
        for tid in ann.target_teams:
            await ws_manager.broadcast_to_team(
                str(tid),
                {
                    "event": "new_announcement",
                    "announcement": AnnouncementOut.model_validate(ann).model_dump(mode="json"),
                },
            )
    else:
        # Broadcast to all teams via a wildcard or iterate all connected teams
        # For now, broadcast to all active WS rooms
        async with ws_manager._lock:
            team_ids = {t for (t, _) in ws_manager._rooms.keys()}
        for tid in team_ids:
            await ws_manager.broadcast_to_team(
                tid,
                {
                    "event": "new_announcement",
                    "announcement": AnnouncementOut.model_validate(ann).model_dump(mode="json"),
                },
            )

    await _write_audit_log(
        db, admin, "create_announcement", "announcement", ann.id,
        detail={"title": body.title, "level": body.level},
        ip_address=request.client.host if request.client else None,
    )

    return AnnouncementOut.model_validate(ann)


@router.patch("/announcements/{announcement_id}", response_model=AnnouncementOut)
async def update_announcement(
    request: Request,
    announcement_id: uuid.UUID,
    body: AnnouncementUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AnnouncementOut:
    """Update an announcement."""
    ann = await db.get(SystemAnnouncement, announcement_id)
    if ann is None:
        raise ResourceNotFoundException("Annonce introuvable.")

    update_data = body.model_dump(exclude_unset=True)
    if not update_data:
        raise ValidationException("Aucun champ à modifier.")

    for key, value in update_data.items():
        setattr(ann, key, value)
    db.add(ann)
    await db.commit()
    await db.refresh(ann)

    await _write_audit_log(
        db, admin, "update_announcement", "announcement", announcement_id,
        detail=update_data,
        ip_address=request.client.host if request.client else None,
    )

    return AnnouncementOut.model_validate(ann)


@router.delete("/announcements/{announcement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_announcement(
    request: Request,
    announcement_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> None:
    """Delete an announcement."""
    ann = await db.get(SystemAnnouncement, announcement_id)
    if ann is None:
        raise ResourceNotFoundException("Annonce introuvable.")

    await _write_audit_log(
        db, admin, "delete_announcement", "announcement", announcement_id,
        ip_address=request.client.host if request.client else None,
    )

    await db.delete(ann)
    await db.commit()


# ══════════════════════════════════════════════════════════════════════════════
# Public announcements endpoint (auth required, NOT admin)
# ══════════════════════════════════════════════════════════════════════════════

public_announcements_router = APIRouter(prefix="/api/announcements", tags=["announcements"])


@public_announcements_router.get("/active", response_model=list[AnnouncementOut])
async def get_active_announcements(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[AnnouncementOut]:
    """Return active announcements filtered for the user's team. Cached 5 min."""
    from app.services import cache_service

    team_id_str = str(user.team_id) if user.team_id else "__none__"
    cache_key = f"announcements:active:{team_id_str}"

    cached = await cache_service.get(cache_key)
    if cached:
        return [AnnouncementOut(**a) for a in cached]

    now = datetime.now(timezone.utc)
    query = select(SystemAnnouncement).where(
        and_(
            SystemAnnouncement.is_active.is_(True),
            (
                SystemAnnouncement.expires_at.is_(None)
                | (SystemAnnouncement.expires_at > now)
            ),
        )
    )

    result = await db.execute(query.order_by(SystemAnnouncement.created_at.desc()))
    all_announcements = list(result.scalars().all())

    # Filter: empty target_teams = for everyone, or user's team in target_teams
    filtered = []
    for ann in all_announcements:
        if not ann.target_teams:
            filtered.append(ann)
        elif user.team_id and user.team_id in ann.target_teams:
            filtered.append(ann)

    out = [AnnouncementOut.model_validate(a) for a in filtered]
    await cache_service.set(
        cache_key, [a.model_dump(mode="json") for a in out], ttl=300,
    )
    return out


# ══════════════════════════════════════════════════════════════════════════════
# Audit log (read-only)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/audit-log", response_model=AuditLogPaginated)
async def list_audit_log(
    request: Request,
    admin_id: uuid.UUID | None = Query(None),
    action: str | None = Query(None),
    target_type: str | None = Query(None),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> AuditLogPaginated:
    """Paginated audit log with optional filters."""
    query = select(AdminAuditLog)

    if admin_id:
        query = query.where(AdminAuditLog.admin_id == admin_id)
    if action:
        query = query.where(AdminAuditLog.action == action)
    if target_type:
        query = query.where(AdminAuditLog.target_type == target_type)
    if date_from:
        query = query.where(AdminAuditLog.created_at >= date_from)
    if date_to:
        query = query.where(AdminAuditLog.created_at <= date_to)

    count_sub = query.subquery()
    total = await db.scalar(select(func.count()).select_from(count_sub)) or 0

    skip = (page - 1) * limit
    result = await db.execute(
        query.order_by(AdminAuditLog.created_at.desc()).offset(skip).limit(limit)
    )
    items = list(result.scalars().all())

    return AuditLogPaginated(
        items=[AuditLogOut.model_validate(a) for a in items],
        total=total, page=page,
        pages=max(1, math.ceil(total / limit)), limit=limit,
    )
