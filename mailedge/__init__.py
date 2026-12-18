"""MailEdge — Official Python SDK for the MailEdge transactional email API."""

from mailedge._http import SDK_VERSION
from mailedge.async_client import AsyncMailEdge
from mailedge.client import MailEdge
from mailedge.models import (
    AuthError,
    MailboxRecord,
    MailEdgeError,
    MailMessageRecord,
    QuotaExceededError,
    RateLimitError,
    ValidationError,
)
from mailedge.webhook import verify_signature

__all__ = [
    "MailEdge",
    "AsyncMailEdge",
    "verify_signature",
    "MailEdgeError",
    "AuthError",
    "ValidationError",
    "RateLimitError",
    "QuotaExceededError",
    "MailboxRecord",
    "MailMessageRecord",
]

__version__ = SDK_VERSION
