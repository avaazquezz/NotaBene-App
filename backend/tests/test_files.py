"""
Branch 5 — File upload / download / delete tests (MinIO mocked).

All MinIO operations are mocked via ``app.state.minio`` so no real object
storage is required.
"""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.exp_file import ExpFile
from app.models.experiment import Experiment
from app.models.team import Team
from app.models.user import User
from app.main import app

# ── Helpers ───────────────────────────────────────────────────────────────────

async def _create_team_and_user(db: AsyncSession) -> tuple[Team, User]:
    """Bootstrap a team + user, return both."""
    team = Team(name="Test Lab", invite_code="TST01")
    db.add(team)
    await db.flush()

    user = User(
        email="filetester@lab.be",
        name="File Tester",
        hashed_password="ignored",
        team_id=team.id,
    )
    db.add(user)
    await db.flush()
    await db.commit()
    return team, user


async def _create_experiment(db: AsyncSession, team_id: uuid.UUID, user_id: uuid.UUID) -> Experiment:
    """Insert a minimal experiment for file-linking tests."""
    exp = Experiment(
        team_id=team_id,
        title="Test Experiment",
        type="Western Blot",
        status="En cours",
        created_by=user_id,
    )
    db.add(exp)
    await db.flush()
    await db.commit()
    return exp


def _auth_headers(user: User) -> dict:
    """Bearer token for a given user."""
    token = create_access_token({"sub": str(user.id)})
    return {"Authorization": f"Bearer {token}"}


def _mock_minio() -> MagicMock:
    """Return a MagicMock that behaves like MinIOService for tests."""
    mock = MagicMock()
    mock.ensure_bucket = AsyncMock()

    async def _upload(file, prefix):
        key = f"{prefix}/mock-uuid_{file.filename}"
        return {
            "minio_key": key,
            "filename": file.filename,
            "size": 1024,
            "content_type": file.content_type or "application/octet-stream",
        }

    mock.upload = _upload
    mock.get_presigned_url = AsyncMock(return_value="https://minio.example.com/presigned/mock-url")
    mock.delete = AsyncMock()
    return mock


@pytest_asyncio.fixture(autouse=True)
async def _setup_minio():
    """Inject a mock MinIO service on app.state before every test."""
    app.state.minio = _mock_minio()
    yield
    # No teardown needed — next test replaces it


# ═══════════════════════════════════════════════════════════════════════════════
# Upload
# ═══════════════════════════════════════════════════════════════════════════════

async def test_upload_file_without_experiment(client: AsyncClient, db: AsyncSession):
    """Upload a file without linking to an experiment — MinIO only, no DB row."""
    team, user = await _create_team_and_user(db)
    headers = _auth_headers(user)

    r = await client.post(
        "/api/files/upload",
        files={"file": ("test.pdf", b"%PDF-1.4 fake content", "application/pdf")},
        data={"exp_id": ""},
        headers=headers,
    )
    assert r.status_code == 201
    data = r.json()
    assert data["minio_key"].startswith(f"general/{team.id}/")
    assert data["filename"] == "test.pdf"
    assert data["size"] == 1024
    assert data["url"] == "https://minio.example.com/presigned/mock-url"
    assert data["id"] is None  # no DB row without exp_id


async def test_upload_file_with_experiment(client: AsyncClient, db: AsyncSession):
    """Upload a file linked to an experiment → MinIO + DB record."""
    team, user = await _create_team_and_user(db)
    exp = await _create_experiment(db, team.id, user.id)
    headers = _auth_headers(user)

    r = await client.post(
        "/api/files/upload",
        files={"file": ("results.pdf", b"%PDF-1.4 results content", "application/pdf")},
        data={"exp_id": str(exp.id)},
        headers=headers,
    )
    assert r.status_code == 201
    data = r.json()
    assert data["minio_key"].startswith(f"experiments/{exp.id}/")
    assert data["filename"] == "results.pdf"
    assert data["size"] == 1024
    assert data["id"] is not None  # DB row created

    # Verify the DB record
    file_uuid = uuid.UUID(data["id"])
    result = await db.execute(select(ExpFile).where(ExpFile.id == file_uuid))
    record = result.scalar_one()
    assert record.exp_id == exp.id
    assert record.filename == "results.pdf"
    assert record.size_bytes == 1024
    assert record.uploaded_by == user.id


async def test_upload_invalid_extension(client: AsyncClient, db: AsyncSession):
    """Reject files with unsupported extensions."""
    team, user = await _create_team_and_user(db)
    headers = _auth_headers(user)

    r = await client.post(
        "/api/files/upload",
        files={"file": ("virus.exe", b"malicious", "application/octet-stream")},
        data={"exp_id": ""},
        headers=headers,
    )
    assert r.status_code == 400
    detail = r.json()["detail"]
    assert "non autorisée" in detail.lower()


async def test_upload_wrong_mime(client: AsyncClient, db: AsyncSession):
    """Reject files whose Content-Type doesn't match the extension."""
    team, user = await _create_team_and_user(db)
    headers = _auth_headers(user)

    r = await client.post(
        "/api/files/upload",
        # .pdf but claims image/png
        files={"file": ("fake.pdf", b"content", "image/png")},
        data={"exp_id": ""},
        headers=headers,
    )
    assert r.status_code == 400
    assert "mime" in r.json()["detail"].lower()


async def test_upload_too_large(client: AsyncClient, db: AsyncSession):
    """Reject files exceeding 50 MB."""
    team, user = await _create_team_and_user(db)
    headers = _auth_headers(user)

    # Generate > 50 MB of fake data
    big = b"X" * (50 * 1024 * 1024 + 1)
    r = await client.post(
        "/api/files/upload",
        files={"file": ("huge.pdf", big, "application/pdf")},
        data={"exp_id": ""},
        headers=headers,
    )
    assert r.status_code == 400
    assert "volumineux" in r.json()["detail"].lower()


async def test_upload_empty_file(client: AsyncClient, db: AsyncSession):
    """Reject zero-byte files."""
    team, user = await _create_team_and_user(db)
    headers = _auth_headers(user)

    r = await client.post(
        "/api/files/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
        data={"exp_id": ""},
        headers=headers,
    )
    assert r.status_code == 400
    assert "vide" in r.json()["detail"].lower()


async def test_upload_path_traversal(client: AsyncClient, db: AsyncSession):
    """Reject filenames containing path separators (path traversal)."""
    team, user = await _create_team_and_user(db)
    headers = _auth_headers(user)

    r = await client.post(
        "/api/files/upload",
        files={"file": ("../../../etc/passwd.pdf", b"%PDF-1.4", "application/pdf")},
        data={"exp_id": ""},
        headers=headers,
    )
    assert r.status_code == 400
    assert "chemin" in r.json()["detail"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
# Download / get file info
# ═══════════════════════════════════════════════════════════════════════════════

async def test_get_file_info(client: AsyncClient, db: AsyncSession):
    """GET /api/files/{id} returns metadata + presigned URL."""
    team, user = await _create_team_and_user(db)
    exp = await _create_experiment(db, team.id, user.id)
    headers = _auth_headers(user)

    # Create a file record directly in DB (bypass upload endpoint)
    ef = ExpFile(
        exp_id=exp.id,
        filename="data.csv",
        minio_key=f"experiments/{exp.id}/abc_data.csv",
        size_bytes=512,
        content_type="text/csv",
        uploaded_by=user.id,
    )
    db.add(ef)
    await db.commit()
    await db.refresh(ef)

    r = await client.get(f"/api/files/{ef.id}", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == str(ef.id)
    assert data["filename"] == "data.csv"
    assert data["url"] == "https://minio.example.com/presigned/mock-url"


async def test_get_file_not_found(client: AsyncClient, db: AsyncSession):
    """GET /api/files/{id} on missing id → 404."""
    team, user = await _create_team_and_user(db)
    headers = _auth_headers(user)

    r = await client.get(f"/api/files/{uuid.uuid4()}", headers=headers)
    assert r.status_code == 404


async def test_get_file_info_unauthenticated(client: AsyncClient):
    """GET /api/files/{id} requires authentication."""
    r = await client.get(f"/api/files/{uuid.uuid4()}")
    assert r.status_code == 401


async def test_get_file_info_wrong_team(client: AsyncClient, db: AsyncSession):
    """A user from a different team cannot access file metadata."""
    team_a, user_a = await _create_team_and_user(db)
    exp_a = await _create_experiment(db, team_a.id, user_a.id)

    ef = ExpFile(
        exp_id=exp_a.id,
        filename="secret.csv",
        minio_key=f"experiments/{exp_a.id}/secret.csv",
        size_bytes=100,
        content_type="text/csv",
        uploaded_by=user_a.id,
    )
    db.add(ef)
    await db.commit()

    # Create a second team + user
    team_b = Team(name="Other Lab", invite_code="OTH01")
    db.add(team_b)
    await db.flush()
    user_b = User(
        email="intruder@lab.be",
        name="Intruder",
        hashed_password="ignored",
        team_id=team_b.id,
    )
    db.add(user_b)
    await db.commit()

    headers_b = _auth_headers(user_b)
    r = await client.get(f"/api/files/{ef.id}", headers=headers_b)
    assert r.status_code == 403


async def test_download_file_redirect(client: AsyncClient, db: AsyncSession):
    """GET /api/files/{id}/download → 307 redirect to presigned URL."""
    team, user = await _create_team_and_user(db)
    exp = await _create_experiment(db, team.id, user.id)
    headers = _auth_headers(user)

    ef = ExpFile(
        exp_id=exp.id,
        filename="report.pdf",
        minio_key=f"experiments/{exp.id}/report.pdf",
        size_bytes=2048,
        content_type="application/pdf",
        uploaded_by=user.id,
    )
    db.add(ef)
    await db.commit()
    await db.refresh(ef)

    r = await client.get(f"/api/files/{ef.id}/download", headers=headers, follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "https://minio.example.com/presigned/mock-url"


async def test_download_wrong_team(client: AsyncClient, db: AsyncSession):
    """A user from a different team cannot download the file."""
    team_a, user_a = await _create_team_and_user(db)
    exp_a = await _create_experiment(db, team_a.id, user_a.id)

    ef = ExpFile(
        exp_id=exp_a.id,
        filename="secret.pdf",
        minio_key=f"experiments/{exp_a.id}/secret.pdf",
        size_bytes=999,
        content_type="application/pdf",
        uploaded_by=user_a.id,
    )
    db.add(ef)
    await db.commit()

    # Create a second team + user
    team_b = Team(name="Other Lab", invite_code="OTH01")
    db.add(team_b)
    await db.flush()
    user_b = User(
        email="intruder@lab.be",
        name="Intruder",
        hashed_password="ignored",
        team_id=team_b.id,
    )
    db.add(user_b)
    await db.commit()

    headers_b = _auth_headers(user_b)
    r = await client.get(f"/api/files/{ef.id}/download", headers=headers_b, follow_redirects=False)
    assert r.status_code == 403


# ═══════════════════════════════════════════════════════════════════════════════
# Delete
# ═══════════════════════════════════════════════════════════════════════════════

async def test_delete_file_success(client: AsyncClient, db: AsyncSession):
    """DELETE /api/files/{id} removes from MinIO + DB."""
    team, user = await _create_team_and_user(db)
    exp = await _create_experiment(db, team.id, user.id)
    headers = _auth_headers(user)

    ef = ExpFile(
        exp_id=exp.id,
        filename="todelete.pdf",
        minio_key=f"experiments/{exp.id}/todelete.pdf",
        size_bytes=0,
        content_type="application/pdf",
        uploaded_by=user.id,
    )
    db.add(ef)
    await db.commit()
    await db.refresh(ef)

    ef_id = ef.id  # cache before expire_all() to avoid lazy-load outside greenlet
    ef_minio_key = ef.minio_key

    r = await client.delete(f"/api/files/{ef_id}", headers=headers)
    assert r.status_code == 204

    # DB row should be gone — expire the identity map so SQLAlchemy re-queries the DB
    db.expire_all()
    result = await db.execute(select(ExpFile).where(ExpFile.id == ef_id))
    assert result.scalar_one_or_none() is None

    # MinIO mock's delete should have been called
    app.state.minio.delete.assert_called_once_with(ef_minio_key)


async def test_delete_file_not_found(client: AsyncClient, db: AsyncSession):
    """DELETE /api/files/{id} on missing id → 404."""
    team, user = await _create_team_and_user(db)
    headers = _auth_headers(user)

    r = await client.delete(f"/api/files/{uuid.uuid4()}", headers=headers)
    assert r.status_code == 404


async def test_delete_wrong_team(client: AsyncClient, db: AsyncSession):
    """A user from a different team cannot delete the file."""
    team_a, user_a = await _create_team_and_user(db)
    exp_a = await _create_experiment(db, team_a.id, user_a.id)

    ef = ExpFile(
        exp_id=exp_a.id,
        filename="victim.pdf",
        minio_key=f"experiments/{exp_a.id}/victim.pdf",
        size_bytes=100,
        content_type="application/pdf",
        uploaded_by=user_a.id,
    )
    db.add(ef)
    await db.commit()

    # Second team + user
    team_b = Team(name="Other Lab X", invite_code="OTHX1")
    db.add(team_b)
    await db.flush()
    user_b = User(
        email="deleter@lab.be",
        name="Deleter",
        hashed_password="ignored",
        team_id=team_b.id,
    )
    db.add(user_b)
    await db.commit()

    headers_b = _auth_headers(user_b)
    r = await client.delete(f"/api/files/{ef.id}", headers=headers_b)
    assert r.status_code == 403  # team check comes first


async def test_delete_not_uploader(client: AsyncClient, db: AsyncSession):
    """A team member who is not the uploader cannot delete the file."""
    team, user_a = await _create_team_and_user(db)
    exp = await _create_experiment(db, team.id, user_a.id)

    ef = ExpFile(
        exp_id=exp.id,
        filename="other.pdf",
        minio_key=f"experiments/{exp.id}/other.pdf",
        size_bytes=50,
        content_type="application/pdf",
        uploaded_by=user_a.id,
    )
    db.add(ef)

    # Second user in the same team
    user_b = User(
        email="colleague@lab.be",
        name="Colleague",
        hashed_password="ignored",
        team_id=team.id,
    )
    db.add(user_b)
    await db.commit()

    headers_b = _auth_headers(user_b)
    r = await client.delete(f"/api/files/{ef.id}", headers=headers_b)
    assert r.status_code == 403  # not the uploader


# ═══════════════════════════════════════════════════════════════════════════════
# Photo upload
# ═══════════════════════════════════════════════════════════════════════════════

async def test_upload_photo_success(client: AsyncClient, db: AsyncSession):
    """POST /api/experiments/{id}/photos stores photo in MinIO."""
    team, user = await _create_team_and_user(db)
    exp = await _create_experiment(db, team.id, user.id)
    headers = _auth_headers(user)

    # Update mock to return photo-like metadata
    async def _photo_upload(file, prefix):
        return {
            "minio_key": f"{prefix}/mock-uuid_photo.jpg",
            "filename": "photo.jpg",
            "size": 5000,
            "content_type": "image/jpeg",
        }
    # Re-create the mock for this test
    new_mock = _mock_minio()
    new_mock.upload = _photo_upload
    app.state.minio = new_mock

    r = await client.post(
        f"/api/experiments/{exp.id}/photos",
        files={"file": ("photo.jpg", b"\xff\xd8\xff\xe0" + b"X" * 5000, "image/jpeg")},
        headers=headers,
    )
    assert r.status_code == 201
    data = r.json()
    assert data["minio_key"].startswith(f"exp-photos/{exp.id}/")
    assert data["filename"] == "photo.jpg"
    assert data["size"] == 5000
    assert data["content_type"] == "image/jpeg"
    assert data["url"] == "https://minio.example.com/presigned/mock-url"


async def test_upload_photo_wrong_team(client: AsyncClient, db: AsyncSession):
    """Cannot upload a photo to another team's experiment."""
    team_a, user_a = await _create_team_and_user(db)
    exp_a = await _create_experiment(db, team_a.id, user_a.id)

    team_b = Team(name="Other Lab", invite_code="OTH02")
    db.add(team_b)
    await db.flush()
    user_b = User(
        email="photo_intruder@lab.be",
        name="Photo Intruder",
        hashed_password="ignored",
        team_id=team_b.id,
    )
    db.add(user_b)
    await db.commit()

    headers_b = _auth_headers(user_b)
    r = await client.post(
        f"/api/experiments/{exp_a.id}/photos",
        files={"file": ("sneaky.jpg", b"data", "image/jpeg")},
        headers=headers_b,
    )
    assert r.status_code == 404


async def test_upload_photo_too_large(client: AsyncClient, db: AsyncSession):
    """Reject photos > 5 MB."""
    team, user = await _create_team_and_user(db)
    exp = await _create_experiment(db, team.id, user.id)
    headers = _auth_headers(user)

    big = b"\xff\xd8\xff\xe0" + b"X" * (5 * 1024 * 1024 + 1)
    r = await client.post(
        f"/api/experiments/{exp.id}/photos",
        files={"file": ("big.jpg", big, "image/jpeg")},
        headers=headers,
    )
    assert r.status_code == 400
    assert "volumineux" in r.json()["detail"].lower()


async def test_upload_photo_wrong_type(client: AsyncClient, db: AsyncSession):
    """Only JPEG/PNG/WebP allowed for photos."""
    team, user = await _create_team_and_user(db)
    exp = await _create_experiment(db, team.id, user.id)
    headers = _auth_headers(user)

    r = await client.post(
        f"/api/experiments/{exp.id}/photos",
        files={"file": ("chart.pdf", b"%PDF-1.4", "application/pdf")},
        headers=headers,
    )
    assert r.status_code == 400
    assert "non autorisée" in r.json()["detail"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
# Auth required
# ═══════════════════════════════════════════════════════════════════════════════

async def test_upload_unauthenticated(client: AsyncClient):
    """All file endpoints require authentication."""
    r = await client.post(
        "/api/files/upload",
        files={"file": ("test.pdf", b"data", "application/pdf")},
    )
    assert r.status_code == 401


async def test_download_unauthenticated(client: AsyncClient):
    r = await client.get(f"/api/files/{uuid.uuid4()}/download")
    assert r.status_code == 401


async def test_delete_unauthenticated(client: AsyncClient):
    r = await client.delete(f"/api/files/{uuid.uuid4()}")
    assert r.status_code == 401


async def test_photo_upload_unauthenticated(client: AsyncClient):
    r = await client.post(
        f"/api/experiments/{uuid.uuid4()}/photos",
        files={"file": ("photo.jpg", b"data", "image/jpeg")},
    )
    assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════════════════════
# Signed public download URLs (/api/files/raw)
# ═══════════════════════════════════════════════════════════════════════════════

def _raw_params(key: str, expires_s: int = 900) -> dict:
    from datetime import timedelta
    from urllib.parse import parse_qs, urlparse

    from app.services.minio_service import signed_download_url

    url = signed_download_url(key, timedelta(seconds=expires_s))
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


def _mock_get_object(data: bytes, content_type: str):
    import io

    app.state.minio.get_object = AsyncMock(return_value=(io.BytesIO(data), "x", len(data), content_type))


async def test_signed_url_points_to_public_api():
    """The URL handed to browsers is on the public API, never http://minio:9000."""
    from datetime import timedelta

    from app.core.config import settings
    from app.services.minio_service import signed_download_url

    url = signed_download_url("experiments/x/abc_photo.png", timedelta(minutes=15))
    assert url.startswith(settings.BACKEND_URL.rstrip("/") + "/api/files/raw?")
    assert "minio:9000" not in url


async def test_raw_download_with_valid_signature(client: AsyncClient):
    """A valid, unexpired signature streams the object without a bearer token."""
    key = "experiments/x/abc123_photo.png"
    _mock_get_object(b"\x89PNG-data", "image/png")

    r = await client.get("/api/files/raw", params=_raw_params(key))
    assert r.status_code == 200
    assert r.content == b"\x89PNG-data"
    assert r.headers["content-type"] == "image/png"
    assert r.headers["content-disposition"].startswith("inline;")
    assert "photo.png" in r.headers["content-disposition"]
    app.state.minio.get_object.assert_awaited_once_with(key)


async def test_raw_download_non_image_is_attachment(client: AsyncClient):
    _mock_get_object(b"a,b\n1,2\n", "text/csv")
    r = await client.get("/api/files/raw", params=_raw_params("experiments/x/abc_data.csv"))
    assert r.status_code == 200
    assert r.headers["content-disposition"].startswith("attachment;")


async def test_raw_download_tampered_key_is_rejected(client: AsyncClient):
    """Reusing a signature for another key must fail (no access to other teams' files)."""
    _mock_get_object(b"secret", "application/pdf")
    p = _raw_params("experiments/mine/abc_report.pdf")
    p["key"] = "experiments/other-team/abc_secret.pdf"

    r = await client.get("/api/files/raw", params=p)
    assert r.status_code == 403
    app.state.minio.get_object.assert_not_awaited()


async def test_raw_download_expired_is_rejected(client: AsyncClient):
    _mock_get_object(b"x", "image/png")
    r = await client.get("/api/files/raw", params=_raw_params("experiments/x/abc.png", expires_s=-10))
    assert r.status_code == 403
    app.state.minio.get_object.assert_not_awaited()


async def test_raw_download_missing_params(client: AsyncClient):
    r = await client.get("/api/files/raw")
    assert r.status_code == 422
