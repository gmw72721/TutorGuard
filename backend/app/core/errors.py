"""Shared application errors."""


class TutorGuardError(Exception):
    """Base application exception."""


class NotFoundError(TutorGuardError):
    """Raised when a requested object does not exist or is soft-deleted."""


class ValidationError(TutorGuardError):
    """Raised when domain validation fails."""
