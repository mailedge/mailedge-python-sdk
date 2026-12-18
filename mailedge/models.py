"""Pydantic models and error classes for the MailEdge SDK."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


# --- Request Models ---


class SendEmailRequest(BaseModel):
    """Payload for sending a transactional email."""

    from_address: str = Field(alias="from")
    to: list[str]
    subject: str
    html: str | None = None
    text: str | None = None
    reply_to: str | None = None
    tags: dict[str, str] | None = None

    model_config = {"populate_by_name": True}


# --- Response Models ---

EmailStatus = Literal[
    "queued", "sending", "delivered", "bounced", "complained", "failed"
]
EmailProvider = Literal["ses", "smtp"]
DomainStatus = Literal["pending", "verified", "failed"]
ApiKeyPermission = Literal["send", "full", "readonly"]
WebhookEvent = Literal[
    "delivered", "bounced", "opened", "clicked", "complained", "failed"
]


class EmailRecord(BaseModel):
    """An email record from the API."""

    id: str
    team_id: str
    from_address: str
    to_addresses: list[str]
    subject: str
    status: EmailStatus
    provider: EmailProvider
    message_id: str | None = None
    created_at: int
    sent_at: int | None = None
    delivered_at: int | None = None
    failed_at: int | None = None
    error_message: str | None = None


class EmailEventRecord(BaseModel):
    """An email event record."""

    id: str
    email_id: str
    type: str
    metadata: str | None = None
    occurred_at: int


class EmailWithEvents(EmailRecord):
    """Email record with associated delivery events."""

    events: list[EmailEventRecord] = []


class DNSRecord(BaseModel):
    """DNS record required for domain verification."""

    type: str
    name: str
    value: str


class DomainRecord(BaseModel):
    """A domain record from the API."""

    id: str
    team_id: str
    domain: str
    status: DomainStatus
    spf_verified: bool
    dkim_verified: bool
    dmarc_verified: bool
    verified_at: int | None = None
    created_at: int


class DomainWithDns(DomainRecord):
    """Domain record with DNS records for verification."""

    dns_records: list[DNSRecord] = []


class ApiKeyRecord(BaseModel):
    """An API key record (list view — no full key)."""

    id: str
    name: str
    prefix: str
    permissions: ApiKeyPermission
    last_used_at: int | None = None
    created_at: int


class WebhookRecord(BaseModel):
    """A webhook record from the API."""

    id: str
    team_id: str
    url: str
    events: list[str]
    secret: str = ""
    enabled: bool = True
    created_at: int


class SuppressionRecord(BaseModel):
    """A suppression list record."""

    email: str
    team_id: str
    reason: str
    created_at: int


# --- Webmail Models ---

MailFolder = Literal["inbox", "sent", "drafts", "trash", "spam", "archive"]
MailDirection = Literal["inbound", "outbound"]


class MailboxRecord(BaseModel):
    """A mailbox: an address the account can send/receive as."""

    id: str
    team_id: str
    address: str
    display_name: str | None = None
    # The one person who reads a personal mailbox; None when the whole team shares it.
    owner_user_id: str | None = None
    created_at: int


class MailMessageRecord(BaseModel):
    """A stored webmail message (inbound or outbound)."""

    id: str
    team_id: str
    mailbox_id: str
    thread_id: str
    direction: MailDirection
    folder: MailFolder
    from_address: str
    from_name: str | None = None
    to_addresses: list[str] = []
    cc_addresses: list[str] = []
    bcc_addresses: list[str] = []
    reply_to: str | None = None
    subject: str = ""
    snippet: str = ""
    text_body: str | None = None
    html_body: str | None = None
    message_id_header: str | None = None
    in_reply_to: str | None = None
    is_read: bool = False
    is_starred: bool = False
    has_attachments: bool = False
    size_bytes: int = 0
    status: EmailStatus = "delivered"
    received_at: int | None = None
    sent_at: int | None = None
    created_at: int


# --- Error Classes ---


class MailEdgeError(Exception):
    """Base exception for all MailEdge SDK errors."""

    def __init__(
        self,
        code: str,
        message: str,
        status: int,
        details: object = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.details = details


class AuthError(MailEdgeError):
    """Raised when the API key is invalid or missing (HTTP 401)."""

    def __init__(self, message: str = "Invalid API key") -> None:
        super().__init__("INVALID_API_KEY", message, 401)


class ValidationError(MailEdgeError):
    """Raised when request validation fails (HTTP 422)."""

    def __init__(self, message: str, details: object = None) -> None:
        super().__init__("VALIDATION_ERROR", message, 422, details)


class RateLimitError(MailEdgeError):
    """Raised when the API rate limit is exceeded (HTTP 429)."""

    def __init__(self, message: str, retry_after: int = 1) -> None:
        super().__init__("RATE_LIMITED", message, 429)
        self.retry_after = retry_after


class QuotaExceededError(MailEdgeError):
    """Raised when the monthly sending quota is exceeded."""

    def __init__(self, message: str) -> None:
        super().__init__("QUOTA_EXCEEDED", message, 429)
