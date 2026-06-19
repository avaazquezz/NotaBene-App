"""
Team endpoints — create, join, manage teams with permissions.

Branch 4: thin routes that validate HTTP concerns, then delegate to TeamRepository.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import (
    AuthorizationException,
    ConflictException,
    ResourceNotFoundException,
    ValidationException,
)
from app.models.user import User
from app.repositories.team_repo import TeamRepository
from app.schemas.team import (
    AccessGrantUpdate,
    AccessGrantsResponse,
    CreateTeamRequest,
    JoinTeamRequest,
    NotebookResponse,
    PermissionsUpdate,
    TeamDetailResponse,
    TeamMemberResponse,
    TeamResponse,
)

router = APIRouter(prefix="/api/teams", tags=["teams"])


# ── Dependency ────────────────────────────────────────────────────────────────

async def get_team_repo(db: AsyncSession = Depends(get_db)) -> TeamRepository:
    return TeamRepository(db)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _build_team_member(user: User, permissions: dict) -> TeamMemberResponse:
    """Construct a TeamMemberResponse from a User ORM object + permissions dict."""
    return TeamMemberResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        lab=user.lab,
        team_id=user.team_id,
        permissions=permissions,
    )


async def _assert_team_creator(
    repo: TeamRepository, team_id: uuid.UUID, current_user: User
) -> None:
    """Raise AuthorizationException if *current_user* is not the team creator."""
    team = await repo.get_team_by_id(team_id)
    if team is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    if team.created_by != current_user.id:
        raise AuthorizationException(
            "Seul le créateur de l'équipe peut effectuer cette action."
        )


async def _assert_team_member(
    repo: TeamRepository, team_id: uuid.UUID, current_user: User
) -> None:
    """Raise AuthorizationException if *current_user* does not belong to the team."""
    if current_user.team_id != team_id:
        raise AuthorizationException("Vous n'appartenez pas à cette équipe.")


# ── POST /api/teams — Create team ─────────────────────────────────────────────

@router.post("", status_code=status.HTTP_201_CREATED, response_model=TeamResponse)
async def create_team(
    body: CreateTeamRequest,
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new team.  The current user becomes the creator + first member.

    Returns the team including the generated 6-character invite code.
    """
    if current_user.team_id is not None:
        raise ConflictException(
            "Vous faites déjà partie d'une équipe.  Quittez-la d'abord avant d'en créer une nouvelle."
        )

    if not body.name or not body.name.strip():
        raise ValidationException("Le nom de l'équipe est obligatoire.")

    team = await repo.create_team(body.name.strip(), current_user.id)
    await db.commit()
    await db.refresh(team)

    return TeamResponse.model_validate(team)


# ── POST /api/teams/join — Join with invite code ──────────────────────────────

@router.post("/join", status_code=status.HTTP_200_OK, response_model=TeamResponse)
async def join_team(
    body: JoinTeamRequest,
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Join an existing team using its 6-character invite code."""
    if current_user.team_id is not None:
        raise ConflictException(
            "Vous faites déjà partie d'une équipe."
        )

    code = body.invite_code.strip().upper()
    if not code:
        raise ValidationException("Le code d'invitation est obligatoire.")

    team = await repo.get_team_by_invite_code(code)
    if team is None:
        raise ResourceNotFoundException(
            "Code invalide. Vérifiez et réessayez."
        )

    # Check if already a member (belt-and-suspenders)
    existing = await repo.get_member(team.id, current_user.id)
    if existing is not None:
        raise ConflictException("Vous êtes déjà membre de cette équipe.")

    await repo.add_member(team.id, current_user.id)
    await db.commit()
    await db.refresh(team)

    return TeamResponse.model_validate(team)


# ── GET /api/teams/my — My team + members ─────────────────────────────────────

@router.get("/me", response_model=TeamDetailResponse)
async def get_my_team(
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
):
    """Return the current user's team along with its member list."""
    if current_user.team_id is None:
        raise ResourceNotFoundException(
            "Vous n'appartenez à aucune équipe."
        )

    team, member_rows = await repo.get_team_with_members(current_user.team_id)
    if team is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    members = [
        _build_team_member(row["user"], row["permissions"])
        for row in member_rows
    ]

    return TeamDetailResponse(
        team=TeamResponse.model_validate(team),
        members=members,
    )


# ── PATCH /api/teams/members/{user_id}/permissions ────────────────────────────

@router.patch("/members/{user_id}/permissions", response_model=dict)
async def update_member_permissions(
    user_id: uuid.UUID,
    body: PermissionsUpdate,
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a team member's per-module permissions (creator only)."""
    if current_user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    team_id = current_user.team_id
    await _assert_team_creator(repo, team_id, current_user)
    await _assert_team_member(repo, team_id, current_user)

    member = await repo.get_member(team_id, user_id)
    if member is None:
        raise ResourceNotFoundException("Ce membre n'appartient pas à votre équipe.")

    await repo.update_permissions(team_id, user_id, body.permissions)
    await db.commit()

    return {"detail": "Permissions mises à jour.", "permissions": body.permissions}


# ── DELETE /api/teams/members/{user_id} — Kick member ──────────────────────────

@router.delete("/members/{user_id}", status_code=status.HTTP_200_OK)
async def kick_member(
    user_id: uuid.UUID,
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a member from the team (creator only).  Cannot kick yourself."""
    if current_user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    team_id = current_user.team_id
    await _assert_team_creator(repo, team_id, current_user)

    if user_id == current_user.id:
        raise ValidationException(
            "Vous ne pouvez pas vous retirer vous-même. Utilisez /leave pour quitter l'équipe."
        )

    success = await repo.remove_member(team_id, user_id)
    if not success:
        raise ResourceNotFoundException("Ce membre n'appartient pas à votre équipe.")

    await db.commit()
    return {"detail": "Membre retiré de l'équipe."}


# ── POST /api/teams/leave — Leave team ─────────────────────────────────────────

@router.post("/leave")
async def leave_team(
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Leave the current team."""
    if current_user.team_id is None:
        raise ConflictException("Vous n'appartenez à aucune équipe.")

    team_id = current_user.team_id

    # Creator cannot leave — they must disband instead
    team = await repo.get_team_by_id(team_id)
    if team is not None and team.created_by == current_user.id:
        raise ConflictException(
            "Le créateur ne peut pas quitter l'équipe. Utilisez la dissolution (DELETE /api/teams) à la place."
        )

    await repo.remove_member(team_id, current_user.id)
    await db.commit()
    return {"detail": "Vous avez quitté l'équipe."}


# ── DELETE /api/teams — Disband team ──────────────────────────────────────────

@router.delete("", status_code=status.HTTP_200_OK)
async def disband_team(
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Disband the team entirely (creator only).

    Sets all members' team_id to NULL, deletes team_members, deletes the team.
    """
    if current_user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    team_id = current_user.team_id
    await _assert_team_creator(repo, team_id, current_user)

    await repo.delete_team(team_id)
    await db.commit()
    return {"detail": "Équipe dissoute."}


# ── GET /api/teams/access-grants ──────────────────────────────────────────────

@router.get("/access-grants", response_model=AccessGrantsResponse)
async def get_access_grants(
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
):
    """Get the team's access grants map (who can see whose notebook)."""
    if current_user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    grants = await repo.get_access_grants(current_user.team_id)
    if grants is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    return AccessGrantsResponse(access_grants=grants)


# ── PATCH /api/teams/access-grants ────────────────────────────────────────────

@router.patch("/access-grants", response_model=AccessGrantsResponse)
async def update_access_grant(
    body: AccessGrantUpdate,
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update who can see whose notebook (creator / PI only)."""
    if current_user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    team_id = current_user.team_id
    await _assert_team_creator(repo, team_id, current_user)

    grants = await repo.update_access_grant(
        team_id=team_id,
        viewer_id=body.viewer_id,
        owner_id=body.owner_id,
        granted=body.granted,
    )
    if grants is None:
        raise ResourceNotFoundException("Équipe introuvable.")

    await db.commit()
    return AccessGrantsResponse(access_grants=grants)


# ── GET /api/teams/members/{user_id}/notebook ─────────────────────────────────

@router.get("/members/{user_id}/notebook", response_model=NotebookResponse)
async def view_member_notebook(
    user_id: uuid.UUID,
    repo: TeamRepository = Depends(get_team_repo),
    current_user: User = Depends(get_current_user),
):
    """View another team member's notebook.

    Requires: the current user has an access grant to view that member's data,
    OR the current user is the team creator (PI).
    """
    if current_user.team_id is None:
        raise AuthorizationException("Vous n'appartenez à aucune équipe.")

    team_id = current_user.team_id

    # Verify the target user belongs to the same team
    member = await repo.get_member(team_id, user_id)
    if member is None:
        raise ResourceNotFoundException("Cet utilisateur n'appartient pas à votre équipe.")

    # PI / creator can always view
    team = await repo.get_team_by_id(team_id)
    is_pi = team is not None and team.created_by == current_user.id

    if not is_pi:
        # Check access grant
        grants = await repo.get_access_grants(team_id)
        viewer_key = str(current_user.id)
        owner_key = str(user_id)
        allowed_viewers = grants.get(viewer_key, []) if grants else []
        if owner_key not in allowed_viewers:
            raise AuthorizationException(
                "Vous n'avez pas l'autorisation de voir le cahier de ce membre."
            )

    data = await repo.get_member_notebook(user_id, team_id)
    return NotebookResponse(**data)
