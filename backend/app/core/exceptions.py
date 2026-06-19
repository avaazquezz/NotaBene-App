"""
Custom exception hierarchy for NotaBene.

Never raise raw HTTPException in routes — use these typed exceptions instead.
See DEVELOPMENT_GUIDE.md Section 11.4.
"""
from __future__ import annotations

from fastapi import HTTPException, status


class NotaBeneException(HTTPException):
    """Base exception for all NotaBene errors."""
    pass


class AuthenticationException(NotaBeneException):
    def __init__(self, detail: str = "Authentication failed"):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


class AuthorizationException(NotaBeneException):
    def __init__(self, detail: str = "Not authorized"):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class ResourceNotFoundException(NotaBeneException):
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class ConflictException(NotaBeneException):
    def __init__(self, detail: str = "Resource conflict"):
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail)


class ValidationException(NotaBeneException):
    def __init__(self, detail: str = "Validation error"):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class FileTooLargeException(ValidationException):
    def __init__(self, detail: str = "File too large"):
        super().__init__(detail=detail)


class InvalidFileTypeException(ValidationException):
    def __init__(self, detail: str = "Invalid file type"):
        super().__init__(detail=detail)


class SuspendedAccountException(AuthorizationException):
    def __init__(self, detail: str = "Account suspended"):
        super().__init__(detail=detail)
