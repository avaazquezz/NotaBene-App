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
from app.schemas.file import FileOut, FileRecordOut, PhotoOut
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

__all__ = [
    # auth
    "AuthResponse",
    "LoginRequest",
    "LogoutRequest",
    "RefreshRequest",
    "RegisterRequest",
    "TokenResponse",
    "UpdateProfileRequest",
    "UserResponse",
    # files
    "FileOut",
    "FileRecordOut",
    "PhotoOut",
    # teams
    "AccessGrantUpdate",
    "AccessGrantsResponse",
    "CreateTeamRequest",
    "JoinTeamRequest",
    "NotebookResponse",
    "PermissionsUpdate",
    "TeamDetailResponse",
    "TeamMemberResponse",
    "TeamResponse",
]
