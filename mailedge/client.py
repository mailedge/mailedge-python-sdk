"""Synchronous MailEdge client — thin wrapper around AsyncMailEdge."""

from __future__ import annotations

import asyncio
from typing import Any

from mailedge.async_client import AsyncMailEdge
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


class MailEdge:
    """Synchronous client for the MailEdge transactional email API.

    Wraps :class:`AsyncMailEdge` using ``asyncio.run()``.

    Example::

        client = MailEdge(api_key="me_live_...")
        result = client.send_email(
            **{"from": "hello@yourdomain.com", "to": ["user@example.com"],
               "subject": "Hello!", "html": "<h1>Hi</h1>"}
        )
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.mailedge.app",
        timeout: float = 30.0,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._timeout = timeout

    def _run(self, coro: Any) -> Any:
        """Run an async coroutine synchronously."""
        return asyncio.run(coro)

    def _client(self) -> AsyncMailEdge:
        return AsyncMailEdge(
            self._api_key,
            base_url=self._base_url,
            timeout=self._timeout,
        )

    # --- Emails ---

    def send_email(self, **kwargs: Any) -> dict[str, Any]:
        """Queue a transactional email for delivery."""
        async def _do() -> dict[str, Any]:
            async with self._client() as c:
                return await c.send_email(**kwargs)
        return self._run(_do())

    def get_email(self, email_id: str) -> EmailWithEvents:
        """Get an email with its delivery events."""
        async def _do() -> EmailWithEvents:
            async with self._client() as c:
                return await c.get_email(email_id)
        return self._run(_do())

    def list_emails(self, **filters: Any) -> list[EmailRecord]:
        """List emails with optional filters."""
        async def _do() -> list[EmailRecord]:
            async with self._client() as c:
                return await c.list_emails(**filters)
        return self._run(_do())

    # --- Domains ---

    def add_domain(self, domain: str) -> DomainWithDns:
        """Register a new domain for verification."""
        async def _do() -> DomainWithDns:
            async with self._client() as c:
                return await c.add_domain(domain)
        return self._run(_do())

    def verify_domain(self, domain_id: str) -> DomainWithDns:
        """Trigger DNS verification for a domain."""
        async def _do() -> DomainWithDns:
            async with self._client() as c:
                return await c.verify_domain(domain_id)
        return self._run(_do())

    def list_domains(self) -> list[DomainWithDns]:
        """List all domains for the team."""
        async def _do() -> list[DomainWithDns]:
            async with self._client() as c:
                return await c.list_domains()
        return self._run(_do())

    def remove_domain(self, domain_id: str) -> None:
        """Remove a domain from the team."""
        async def _do() -> None:
            async with self._client() as c:
                return await c.remove_domain(domain_id)
        self._run(_do())

    # --- API Keys ---

    def create_api_key(
        self, name: str, permissions: str = "send",
    ) -> dict[str, Any]:
        """Create a new API key. The full key is returned only once."""
        async def _do() -> dict[str, Any]:
            async with self._client() as c:
                return await c.create_api_key(name, permissions)
        return self._run(_do())

    def list_api_keys(self) -> list[ApiKeyRecord]:
        """List all active API keys."""
        async def _do() -> list[ApiKeyRecord]:
            async with self._client() as c:
                return await c.list_api_keys()
        return self._run(_do())

    def revoke_api_key(self, key_id: str) -> None:
        """Revoke an API key immediately."""
        async def _do() -> None:
            async with self._client() as c:
                return await c.revoke_api_key(key_id)
        self._run(_do())

    # --- Webhooks ---

    def register_webhook(
        self, url: str, events: list[str],
    ) -> WebhookRecord:
        """Register a new webhook endpoint."""
        async def _do() -> WebhookRecord:
            async with self._client() as c:
                return await c.register_webhook(url, events)
        return self._run(_do())

    def list_webhooks(self) -> list[WebhookRecord]:
        """List all webhooks for the team."""
        async def _do() -> list[WebhookRecord]:
            async with self._client() as c:
                return await c.list_webhooks()
        return self._run(_do())

    def delete_webhook(self, webhook_id: str) -> None:
        """Delete a webhook."""
        async def _do() -> None:
            async with self._client() as c:
                return await c.delete_webhook(webhook_id)
        self._run(_do())

    # --- Suppressions ---

    def add_suppression(self, email: str, reason: str = "manual") -> None:
        """Add an email to the suppression list."""
        async def _do() -> None:
            async with self._client() as c:
                return await c.add_suppression(email, reason)
        self._run(_do())

    def remove_suppression(self, email: str) -> None:
        """Remove an email from the suppression list."""
        async def _do() -> None:
            async with self._client() as c:
                return await c.remove_suppression(email)
        self._run(_do())

    def list_suppressions(
        self, page: int = 1, per_page: int = 50,
    ) -> list[SuppressionRecord]:
        """List suppressed emails with pagination."""
        async def _do() -> list[SuppressionRecord]:
            async with self._client() as c:
                return await c.list_suppressions(page=page, per_page=per_page)
        return self._run(_do())

    def check_suppression(self, email: str) -> bool:
        """Check if an email is on the suppression list."""
        async def _do() -> bool:
            async with self._client() as c:
                return await c.check_suppression(email)
        return self._run(_do())

    # --- Mailboxes (webmail) ---

    def list_mailboxes(self) -> list[MailboxRecord]:
        """List the account's mailboxes."""
        async def _do() -> list[MailboxRecord]:
            async with self._client() as c:
                return await c.list_mailboxes()
        return self._run(_do())

    def create_mailbox(
        self,
        address: str,
        display_name: str | None = None,
        *,
        owner_user_id: str | None = None,
    ) -> MailboxRecord:
        """Create a mailbox: shared, or personal to the member ``owner_user_id``."""
        async def _do() -> MailboxRecord:
            async with self._client() as c:
                return await c.create_mailbox(
                    address, display_name, owner_user_id=owner_user_id,
                )
        return self._run(_do())

    # --- Messages ---

    def list_messages(
        self,
        folder: str = "inbox",
        *,
        q: str | None = None,
        page: int = 1,
        per_page: int = 50,
    ) -> list[MailMessageRecord]:
        """List messages in a folder, or search when ``q`` is set."""
        async def _do() -> list[MailMessageRecord]:
            async with self._client() as c:
                return await c.list_messages(folder, q=q, page=page, per_page=per_page)
        return self._run(_do())

    def get_message(self, message_id: str) -> dict[str, Any]:
        """Fetch a message with its body and attachments."""
        async def _do() -> dict[str, Any]:
            async with self._client() as c:
                return await c.get_message(message_id)
        return self._run(_do())

    def update_message(self, message_id: str, **fields: Any) -> MailMessageRecord:
        """Update flags or move a message."""
        async def _do() -> MailMessageRecord:
            async with self._client() as c:
                return await c.update_message(message_id, **fields)
        return self._run(_do())

    def delete_message(self, message_id: str) -> None:
        """Trash a message (or permanently delete if already trashed)."""
        async def _do() -> None:
            async with self._client() as c:
                return await c.delete_message(message_id)
        self._run(_do())

    # --- Send & drafts ---

    def send_mail(
        self, to: list[str], subject: str = "", **kwargs: Any,
    ) -> MailMessageRecord:
        """Compose and send a webmail message."""
        async def _do() -> MailMessageRecord:
            async with self._client() as c:
                return await c.send_mail(to, subject, **kwargs)
        return self._run(_do())

    def list_drafts(self) -> list[MailMessageRecord]:
        """List saved drafts."""
        async def _do() -> list[MailMessageRecord]:
            async with self._client() as c:
                return await c.list_drafts()
        return self._run(_do())

    def save_draft(self, **fields: Any) -> MailMessageRecord:
        """Create a draft."""
        async def _do() -> MailMessageRecord:
            async with self._client() as c:
                return await c.save_draft(**fields)
        return self._run(_do())

    def update_draft(self, draft_id: str, **fields: Any) -> MailMessageRecord:
        """Update a draft in place."""
        async def _do() -> MailMessageRecord:
            async with self._client() as c:
                return await c.update_draft(draft_id, **fields)
        return self._run(_do())

    def delete_draft(self, draft_id: str) -> None:
        """Delete a draft."""
        async def _do() -> None:
            async with self._client() as c:
                return await c.delete_draft(draft_id)
        self._run(_do())
