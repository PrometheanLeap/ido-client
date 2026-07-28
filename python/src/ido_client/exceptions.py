"""Exception hierarchy for the Ido client."""

from __future__ import annotations


class IdoError(Exception):
    """Base exception for all Ido client errors."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class IdoAuthError(IdoError):
    """Authentication or authorization failed (401/403)."""


class IdoNotFoundError(IdoError):
    """A surface or task was not found (404)."""


class IdoValidationError(IdoError):
    """The server rejected the payload (400/422)."""

    def __init__(self, message: str, *, issues: list[str] | None = None) -> None:
        super().__init__(message)
        self.issues = issues or []


class IdoConflictError(IdoError):
    """The surface is in a state that does not allow the action (409)."""


class IdoTimeoutError(IdoError):
    """A polling or callback wait timed out."""


class IdoProtocolError(IdoError):
    """A JSON-RPC or MCP response was malformed or returned an error."""
