from typing import Any


class DomainError(Exception):
    """A rule stopped the request. The code is stable; the message is for people."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}
