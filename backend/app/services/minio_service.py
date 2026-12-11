"""
MinIO object-storage service.

All file I/O goes through this single service.  Callers never touch the
MinIO client directly — they call upload / download / delete / presigned_url.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import io
import logging
import os
import time
import uuid
from datetime import timedelta
from urllib.parse import urlencode
from uuid import uuid4

from fastapi import UploadFile
from minio import Minio
from minio.error import S3Error

from app.core.config import settings
from app.core.exceptions import FileTooLargeException, InvalidFileTypeException

logger = logging.getLogger(__name__)

# ── Allowed formats ───────────────────────────────────────────────────────────

# Map of lowercase extension → canonical MIME type used for uploads.
# Used to validate both extension AND content-type in upload routes.
ALLOWED_EXTENSIONS: dict[str, str] = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "gif": "image/gif",
    "csv": "text/csv",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
    "txt": "text/plain",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
}

PHOTO_EXTENSIONS: set[str] = {"png", "jpg", "jpeg", "webp"}


# ── Service ───────────────────────────────────────────────────────────────────


class MinIOService:
    """Encapsulates all MinIO operations for the NotaBene backend."""

    bucket: str = settings.MINIO_BUCKET

    def __init__(self) -> None:
        self.client = Minio(
            f"{settings.MINIO_HOST}:{settings.MINIO_PORT}",
            access_key=settings.MINIO_ROOT_USER,
            secret_key=settings.MINIO_ROOT_PASSWORD,
            secure=False,
        )

    # ── Bucket management ─────────────────────────────────────────────────

    async def ensure_bucket(self) -> None:
        """Create the application bucket if it doesn't already exist."""
        try:
            found = await asyncio.to_thread(self.client.bucket_exists, self.bucket)
        except S3Error as exc:
            logger.error("MinIO bucket check failed: %s", exc)
            raise
        if not found:
            await asyncio.to_thread(self.client.make_bucket, self.bucket)
            logger.info("MinIO bucket %s created", self.bucket)
        else:
            logger.info("MinIO bucket %s already exists", self.bucket)

    # ── Upload ────────────────────────────────────────────────────────────

    async def upload(self, file: UploadFile, prefix: str) -> dict:
        """Upload a file into ``prefix/`` inside the bucket.

        Returns a dict with ``minio_key``, ``filename``, ``size``,
        ``content_type`` that callers can persist in the database.
        """
        # Sanitize filename to prevent path traversal
        safe_filename = os.path.basename(file.filename)
        key = f"{prefix}/{uuid.uuid4().hex}_{safe_filename}"
        data = await file.read()
        length = len(data)

        await asyncio.to_thread(
            self.client.put_object,
            self.bucket,
            key,
            io.BytesIO(data),
            length,
            content_type=file.content_type,
        )
        logger.info("MinIO upload: %s (%d bytes)", key, length)

        return {
            "minio_key": key,
            "filename": safe_filename,
            "size": length,
            "content_type": file.content_type,
        }

    # ── Presigned URL ─────────────────────────────────────────────────────

    async def get_presigned_url(
        self, key: str, expires: timedelta = timedelta(minutes=15)
    ) -> str:
        """Return a time-limited GET URL usable directly by browsers.

        MinIO lives on the private Docker network, so its own presigned URLs
        (``http://minio:9000/...``) are unreachable from a browser.  Instead we
        hand out a URL on the public API (``/api/files/raw``) carrying an HMAC
        signature over the key and expiry; that endpoint streams the object.
        """
        return signed_download_url(key, expires)

    async def get_internal_url(
        self, key: str, expires: timedelta = timedelta(minutes=15)
    ) -> str:
        """Native MinIO presigned URL — only reachable from inside the Docker
        network (e.g. WeasyPrint rendering exports in the backend container)."""
        return await asyncio.to_thread(
            self.client.presigned_get_object, self.bucket, key, expires=expires
        )

    # ── Download ──────────────────────────────────────────────────────────

    async def get_object(self, key: str) -> tuple[io.BytesIO, str, int, str]:
        """Low-level download: returns (data_stream, filename, size, content_type)."""
        def _download() -> tuple[io.BytesIO, str, int, str]:
            response = self.client.get_object(self.bucket, key)
            try:
                data = io.BytesIO(response.read())
                filename = response.getheader("Content-Disposition") or key.rsplit("/", 1)[-1]
                size = int(response.getheader("Content-Length", 0))
                content_type = response.getheader("Content-Type", "application/octet-stream")
            finally:
                response.close()
                response.release_conn()
            return data, filename, size, content_type

        return await asyncio.to_thread(_download)

    # ── Delete ────────────────────────────────────────────────────────────

    async def delete(self, key: str) -> None:
        """Remove an object from the bucket.  No-op if the key doesn't exist."""
        try:
            await asyncio.to_thread(self.client.remove_object, self.bucket, key)
            logger.info("MinIO delete: %s", key)
        except S3Error as exc:
            if exc.code == "NoSuchKey":
                logger.warning("MinIO delete skipped (key not found): %s", key)
            else:
                raise


# ── Signed public download URLs ───────────────────────────────────────────────

def _download_signature(key: str, exp: int) -> str:
    msg = f"file-download\n{key}\n{exp}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), msg, hashlib.sha256).hexdigest()


def signed_download_url(key: str, expires: timedelta = timedelta(minutes=15)) -> str:
    """Absolute URL on the public API that serves *key* until it expires."""
    exp = int(time.time() + expires.total_seconds())
    query = urlencode({"key": key, "exp": exp, "sig": _download_signature(key, exp)})
    return f"{settings.BACKEND_URL.rstrip('/')}/api/files/raw?{query}"


def verify_download_signature(key: str, exp: int, sig: str) -> bool:
    """True if *sig* was issued for *key*/*exp* and has not expired."""
    if exp < time.time():
        return False
    return hmac.compare_digest(_download_signature(key, exp), sig)


# ── File validation helpers ───────────────────────────────────────────────────

def validate_file_upload(
    file: UploadFile,
    max_bytes: int = 50 * 1024 * 1024,
    allowed: dict[str, str] | None = None,
) -> str:
    """Validate a multipart file upload.

    Checks:
      1. Extension is in the allowed set.
      2. Content-Type header matches the canonical type.
      3. Size does not exceed *max_bytes*.

    Returns the lowercased extension on success.
    Raises ``InvalidFileTypeException`` or ``FileTooLargeException`` on failure.
    """
    allowed = allowed or ALLOWED_EXTENSIONS

    # Extension
    if not file.filename:
        raise InvalidFileTypeException("Nom de fichier manquant.")
    parts = file.filename.rsplit(".", 1)
    if len(parts) != 2:
        raise InvalidFileTypeException(
            f"Extension de fichier non reconnue : {file.filename}. "
            f"Extensions acceptées : {', '.join(sorted(allowed))}"
        )
    ext = parts[1].lower()
    canonical_mime = allowed.get(ext)
    if canonical_mime is None:
        raise InvalidFileTypeException(
            f"Extension .{ext} non autorisée. "
            f"Extensions acceptées : {', '.join(sorted(allowed))}"
        )

    # Sanitize filename (path traversal protection)
    safe = os.path.basename(file.filename)
    if safe != file.filename:
        raise InvalidFileTypeException("Nom de fichier non valide (chemin détecté).")

    # Content-Type
    if file.content_type != canonical_mime:
        raise InvalidFileTypeException(
            f"Type MIME ne correspond pas à l'extension : {file.content_type}. "
            f"Attendu pour .{ext} : {canonical_mime}"
        )

    # Size — peek at the file.spool (max_bytes + 1 to detect overflow)
    raw = file.file.read(max_bytes + 1)
    file.file.seek(0)
    if len(raw) > max_bytes:
        mb = max_bytes // (1024 * 1024)
        raise FileTooLargeException(
            f"Fichier trop volumineux (max {mb} Mo)."
        )
    if len(raw) == 0:
        raise InvalidFileTypeException("Fichier vide.")

    return ext
