"""Shared HTTP helpers for mapping API errors to SDK exceptions."""

from __future__ import annotations

from typing import Any

from mailedge.models import (
    AuthError,
    MailEdgeError,
    QuotaExceededError,
    RateLimitError,
    ValidationError,
)

SDK_VERSION = "0.1.1"


def default_headers(api_key: str) -> dict[str, str]:
    """Return the default headers for every API request."""
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "X-MailEdge-SDK": f"python/{SDK_VERSION}",
    }


def raise_for_error(status: int, body: dict[str, Any]) -> None:
    """Raise the appropriate SDK exception from an error response body."""
    if body.get("success") is not False:
        return

    err = body.get("error", {})
    code: str = err.get("code", "UNKNOWN")
    message: str = err.get("message", "Unknown error")
    details = err.get("details")

    if status == 401:
        raise AuthError(message)
    if status == 422:
        raise ValidationError(message, details)
    if code == "QUOTA_EXCEEDED":
        raise QuotaExceededError(message)
    if status == 429:
        raise RateLimitError(message)

    raise MailEdgeError(code, message, status, details)
