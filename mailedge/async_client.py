"""Async MailEdge client built on httpx."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from mailedge._http import default_headers, raise_for_error
from mailedge.models import (
    ApiKeyRecord,
    DomainWithDns,
    EmailRecord,
    EmailWithEvents,
    MailboxRecord,
    MailMessageRecord,
    SuppressionRecord,
    WebhookRecord,
)

_DEFAULT_BASE_URL = "https://api.mailedge.app"


class AsyncMailEdge:
    """Async client for the MailEdge transactional email API.

    Use as an async context manager for automatic resource cleanup::

        async with AsyncMailEdge(api_key="me_live_...") as client:
            await client.send_email(...)
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = _DEFAULT_BASE_URL,
        timeout: float = 30.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers=default_headers(api_key),
            timeout=timeout,
        )

    async def __aenter__(self) -> AsyncMailEdge:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    # --- Private helpers ---

    async def _request(
        self, method: str, path: str, *, json: Any = None,
    ) -> dict[str, Any]:
        resp = await self._client.request(method, path, json=json)
        body: dict[str, Any] = resp.json()
        if not resp.is_success:
            raise_for_error(resp.status_code, body)
        if body.get("success") is False:
            raise_for_error(resp.status_code, body)
        return body

    # --- Emails ---

    async def send_email(self, **kwargs: Any) -> dict[str, Any]:
        """Queue a transactional email for delivery."""
        body = await self._request("POST", "/v1/emails", json=kwargs)
        return body["data"]

    async def get_email(self, email_id: str) -> EmailWithEvents:
        """Get an email with its delivery events."""
        body = await self._request("GET", f"/v1/emails/{email_id}")
        return EmailWithEvents.model_validate(body["data"])

    async def list_emails(self, **filters: Any) -> list[EmailRecord]:
        """List emails with optional filters."""
        params = {k: v for k, v in filters.items() if v is not None}
        qs = "&".join(f"{k}={v}" for k, v in params.items())
        path = f"/v1/emails?{qs}" if qs else "/v1/emails"
        body = await self._request("GET", path)
        return [EmailRecord.model_validate(e) for e in body["data"]]

    # --- Domains ---

    async def add_domain(self, domain: str) -> DomainWithDns:
        """Register a new domain for verification."""
        body = await self._request("POST", "/v1/domains", json={"domain": domain})
        return DomainWithDns.model_validate(body["data"])

    async def verify_domain(self, domain_id: str) -> DomainWithDns:
        """Trigger DNS verification for a domain."""
        body = await self._request("POST", f"/v1/domains/{domain_id}/verify")
        return DomainWithDns.model_validate(body["data"])

    async def list_domains(self) -> list[DomainWithDns]:
        """List all domains for the team."""
        body = await self._request("GET", "/v1/domains")
        return [DomainWithDns.model_validate(d) for d in body["data"]]

    async def remove_domain(self, domain_id: str) -> None:
        """Remove a domain from the team."""
        await self._request("DELETE", f"/v1/domains/{domain_id}")

    # --- API Keys ---

    async def create_api_key(
        self, name: str, permissions: str = "send",
    ) -> dict[str, Any]:
        """Create a new API key. The full key is returned only once."""
        body = await self._request(
            "POST", "/v1/api-keys",
            json={"name": name, "permissions": permissions},
        )
        return body["data"]

    async def list_api_keys(self) -> list[ApiKeyRecord]:
        """List all active API keys."""
        body = await self._request("GET", "/v1/api-keys")
        return [ApiKeyRecord.model_validate(k) for k in body["data"]]

    async def revoke_api_key(self, key_id: str) -> None:
        """Revoke an API key immediately."""
        await self._request("DELETE", f"/v1/api-keys/{key_id}")

    # --- Webhooks ---

    async def register_webhook(
        self, url: str, events: list[str],
    ) -> WebhookRecord:
        """Register a new webhook endpoint."""
        body = await self._request(
            "POST", "/v1/webhooks", json={"url": url, "events": events},
        )
        return WebhookRecord.model_validate(body["data"])

    async def list_webhooks(self) -> list[WebhookRecord]:
        """List all webhooks for the team."""
        body = await self._request("GET", "/v1/webhooks")
        return [WebhookRecord.model_validate(w) for w in body["data"]]

    async def delete_webhook(self, webhook_id: str) -> None:
        """Delete a webhook."""
        await self._request("DELETE", f"/v1/webhooks/{webhook_id}")

    # --- Suppressions ---

    async def add_suppression(
        self, email: str, reason: str = "manual",
    ) -> None:
        """Add an email to the suppression list."""
        await self._request(
            "POST", "/v1/suppressions",
            json={"email": email, "reason": reason},
        )

    async def remove_suppression(self, email: str) -> None:
        """Remove an email from the suppression list."""
        await self._request(
            "DELETE", f"/v1/suppressions/{quote(email, safe='')}",
        )

    async def list_suppressions(
        self, page: int = 1, per_page: int = 50,
    ) -> list[SuppressionRecord]:
        """List suppressed emails with pagination."""
        body = await self._request(
            "GET", f"/v1/suppressions?page={page}&per_page={per_page}",
        )
        return [SuppressionRecord.model_validate(s) for s in body["data"]]

    async def check_suppression(self, email: str) -> bool:
        """Check if an email is on the suppression list."""
        try:
            entries = await self.list_suppressions(per_page=100)
            return any(s.email == email for s in entries)
        except Exception:
            return False

    # --- Mailboxes (webmail) ---

    async def list_mailboxes(self) -> list[MailboxRecord]:
        """List the account's mailboxes."""
        body = await self._request("GET", "/v1/mailboxes")
        return [MailboxRecord.model_validate(m) for m in body["data"]]

    async def create_mailbox(
        self,
        address: str,
        display_name: str | None = None,
        *,
        owner_user_id: str | None = None,
    ) -> MailboxRecord:
        """Create a mailbox (an address you can send/receive as).

        Shared with the whole team, or personal to the member ``owner_user_id``.
        """
        payload: dict[str, Any] = {"address": address}
        if display_name is not None:
            payload["display_name"] = display_name
        if owner_user_id is not None:
            payload["owner_user_id"] = owner_user_id
        body = await self._request("POST", "/v1/mailboxes", json=payload)
        return MailboxRecord.model_validate(body["data"])

    # --- Messages ---

    async def list_messages(
        self,
        folder: str = "inbox",
        *,
        q: str | None = None,
        page: int = 1,
        per_page: int = 50,
    ) -> list[MailMessageRecord]:
        """List messages in a folder, or search when ``q`` is set."""
        params: dict[str, Any] = {"folder": folder, "page": page, "per_page": per_page}
        if q:
            params["q"] = q
        qs = "&".join(f"{k}={quote(str(v), safe='')}" for k, v in params.items())
        body = await self._request("GET", f"/v1/mail/messages?{qs}")
        return [MailMessageRecord.model_validate(m) for m in body["data"]]

    async def get_message(self, message_id: str) -> dict[str, Any]:
        """Fetch a message with its body and attachments."""
        body = await self._request("GET", f"/v1/mail/messages/{message_id}")
        return body["data"]

    async def update_message(
        self, message_id: str, **fields: Any,
    ) -> MailMessageRecord:
        """Update flags (is_read, is_starred) or move (folder) a message."""
        body = await self._request(
            "PATCH", f"/v1/mail/messages/{message_id}", json=fields,
        )
        return MailMessageRecord.model_validate(body["data"])

    async def delete_message(self, message_id: str) -> None:
        """Trash a message (or permanently delete if already trashed)."""
        await self._request("DELETE", f"/v1/mail/messages/{message_id}")

    # --- Send & drafts ---

    async def send_mail(
        self, to: list[str], subject: str = "", **kwargs: Any,
    ) -> MailMessageRecord:
        """Compose and send a webmail message."""
        payload: dict[str, Any] = {"to": to, "subject": subject, **kwargs}
        body = await self._request("POST", "/v1/mail/send", json=payload)
        return MailMessageRecord.model_validate(body["data"])

    async def list_drafts(self) -> list[MailMessageRecord]:
        """List saved drafts."""
        body = await self._request("GET", "/v1/mail/drafts")
        return [MailMessageRecord.model_validate(m) for m in body["data"]]

    async def save_draft(self, **fields: Any) -> MailMessageRecord:
        """Create a draft."""
        body = await self._request("POST", "/v1/mail/drafts", json=fields)
        return MailMessageRecord.model_validate(body["data"])

    async def update_draft(self, draft_id: str, **fields: Any) -> MailMessageRecord:
        """Update a draft in place."""
        body = await self._request("PUT", f"/v1/mail/drafts/{draft_id}", json=fields)
        return MailMessageRecord.model_validate(body["data"])

    async def delete_draft(self, draft_id: str) -> None:
        """Delete a draft."""
        await self._request("DELETE", f"/v1/mail/drafts/{draft_id}")
