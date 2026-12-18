"""Tests for the async MailEdge client."""

import pytest
import httpx
import respx

from mailedge.async_client import AsyncMailEdge
from mailedge.models import (
    AuthError,
    ValidationError,
    QuotaExceededError,
    RateLimitError,
)

BASE = "https://api.mailedge.app"


@pytest.fixture
def mock_api():
    with respx.mock(base_url=BASE) as rsp:
        yield rsp


@pytest.fixture
def client():
    return AsyncMailEdge(api_key="me_live_test123")


# --- Email Tests ---


class TestAsyncEmails:
    async def test_send_email(self, mock_api, client) -> None:
        mock_api.post("/v1/emails").mock(
            return_value=httpx.Response(
                202,
                json={"success": True, "data": {"id": "eml_123", "status": "queued"}},
            )
        )
        async with client:
            result = await client.send_email(
                **{"from": "a@b.com", "to": ["c@d.com"], "subject": "Hi", "html": "<p>Hi</p>"}
            )
        assert result["id"] == "eml_123"
        assert result["status"] == "queued"

    async def test_get_email(self, mock_api, client) -> None:
        mock_api.get("/v1/emails/eml_123").mock(
            return_value=httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "id": "eml_123", "team_id": "t1", "from_address": "a@b.com",
                        "to_addresses": ["c@d.com"], "subject": "Hi", "status": "delivered",
                        "provider": "ses", "created_at": 1000, "events": [],
                    },
                },
            )
        )
        async with client:
            email = await client.get_email("eml_123")
        assert email.id == "eml_123"
        assert email.status == "delivered"
        assert email.events == []

    async def test_list_emails(self, mock_api, client) -> None:
        mock_api.get("/v1/emails").mock(
            return_value=httpx.Response(
                200, json={"success": True, "data": [], "meta": {"page": 1, "per_page": 50, "total": 0}},
            )
        )
        async with client:
            emails = await client.list_emails()
        assert emails == []

    async def test_list_emails_with_filters(self, mock_api, client) -> None:
        mock_api.get(url__regex=r"/v1/emails\?.*status=delivered").mock(
            return_value=httpx.Response(
                200, json={"success": True, "data": [], "meta": {"page": 1, "per_page": 50, "total": 0}},
            )
        )
        async with client:
            await client.list_emails(status="delivered", page=1)


# --- Domain Tests ---


class TestAsyncDomains:
    async def test_add_domain(self, mock_api, client) -> None:
        mock_api.post("/v1/domains").mock(
            return_value=httpx.Response(
                201,
                json={
                    "success": True,
                    "data": {
                        "id": "dom_1", "team_id": "t1", "domain": "example.com",
                        "status": "pending", "spf_verified": False, "dkim_verified": False,
                        "dmarc_verified": False, "verified_at": None, "created_at": 1000,
                        "dns_records": [{"type": "TXT", "name": "@", "value": "v=spf1..."}],
                    },
                },
            )
        )
        async with client:
            domain = await client.add_domain("example.com")
        assert domain.domain == "example.com"
        assert domain.status == "pending"
        assert len(domain.dns_records) == 1

    async def test_verify_domain(self, mock_api, client) -> None:
        mock_api.post("/v1/domains/dom_1/verify").mock(
            return_value=httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "id": "dom_1", "team_id": "t1", "domain": "example.com",
                        "status": "verified", "spf_verified": True, "dkim_verified": True,
                        "dmarc_verified": False, "verified_at": 2000, "created_at": 1000,
                        "dns_records": [],
                    },
                },
            )
        )
        async with client:
            domain = await client.verify_domain("dom_1")
        assert domain.status == "verified"
        assert domain.spf_verified is True

    async def test_list_domains(self, mock_api, client) -> None:
        mock_api.get("/v1/domains").mock(
            return_value=httpx.Response(200, json={"success": True, "data": []}),
        )
        async with client:
            domains = await client.list_domains()
        assert domains == []

    async def test_remove_domain(self, mock_api, client) -> None:
        route = mock_api.delete("/v1/domains/dom_123").mock(
            return_value=httpx.Response(
                200, json={"success": True, "data": {"deleted": True}},
            ),
        )
        async with client:
            await client.remove_domain("dom_123")
        assert route.called


# --- Suppression Tests ---


class TestAsyncSuppressions:
    async def test_list_suppressions(self, mock_api, client) -> None:
        mock_api.get("/v1/suppressions?page=1&per_page=50").mock(
            return_value=httpx.Response(
                200,
                json={
                    "success": True,
                    "data": [
                        {
                            "email": "bad@example.com",
                            "team_id": "t1",
                            "reason": "bounce",
                            "created_at": 1000,
                        },
                    ],
                    "meta": {"page": 1, "per_page": 50, "total": 1},
                },
            )
        )
        async with client:
            entries = await client.list_suppressions()
        assert len(entries) == 1
        assert entries[0].email == "bad@example.com"
        assert entries[0].reason == "bounce"

    async def test_check_suppression_uses_list_endpoint(self, mock_api, client) -> None:
        mock_api.get("/v1/suppressions?page=1&per_page=100").mock(
            return_value=httpx.Response(
                200,
                json={
                    "success": True,
                    "data": [
                        {
                            "email": "bad@example.com",
                            "team_id": "t1",
                            "reason": "bounce",
                            "created_at": 1000,
                        },
                    ],
                    "meta": {"page": 1, "per_page": 100, "total": 1},
                },
            )
        )
        async with client:
            assert await client.check_suppression("bad@example.com") is True
            assert await client.check_suppression("ok@example.com") is False


# --- API Key Tests ---


class TestAsyncApiKeys:
    async def test_create_api_key(self, mock_api, client) -> None:
        mock_api.post("/v1/api-keys").mock(
            return_value=httpx.Response(
                201,
                json={
                    "success": True,
                    "data": {
                        "id": "key_1", "name": "prod", "key": "me_live_full",
                        "prefix": "me_live_ful", "permissions": "send", "created_at": 1000,
                    },
                },
            )
        )
        async with client:
            key = await client.create_api_key("prod", "send")
        assert key["key"] == "me_live_full"

    async def test_list_api_keys(self, mock_api, client) -> None:
        mock_api.get("/v1/api-keys").mock(
            return_value=httpx.Response(200, json={"success": True, "data": []}),
        )
        async with client:
            keys = await client.list_api_keys()
        assert keys == []

    async def test_revoke_api_key(self, mock_api, client) -> None:
        mock_api.delete("/v1/api-keys/key_1").mock(
            return_value=httpx.Response(200, json={"success": True, "data": {"deleted": True}}),
        )
        async with client:
            await client.revoke_api_key("key_1")


# --- Error Tests ---


class TestAsyncErrors:
    async def test_auth_error(self, mock_api, client) -> None:
        mock_api.get("/v1/domains").mock(
            return_value=httpx.Response(
                401, json={"success": False, "error": {"code": "INVALID_API_KEY", "message": "Bad key"}},
            )
        )
        with pytest.raises(AuthError):
            async with client:
                await client.list_domains()

    async def test_validation_error(self, mock_api, client) -> None:
        mock_api.post("/v1/emails").mock(
            return_value=httpx.Response(
                422,
                json={"success": False, "error": {"code": "VALIDATION_ERROR", "message": "Invalid", "details": []}},
            )
        )
        with pytest.raises(ValidationError):
            async with client:
                await client.send_email()

    async def test_quota_exceeded(self, mock_api, client) -> None:
        mock_api.post("/v1/emails").mock(
            return_value=httpx.Response(
                429,
                json={"success": False, "error": {"code": "QUOTA_EXCEEDED", "message": "Quota reached"}},
            )
        )
        with pytest.raises(QuotaExceededError):
            async with client:
                await client.send_email()

    async def test_rate_limit_error(self, mock_api, client) -> None:
        mock_api.post("/v1/emails").mock(
            return_value=httpx.Response(
                429,
                json={"success": False, "error": {"code": "RATE_LIMITED", "message": "Slow down"}},
            )
        )
        with pytest.raises(RateLimitError):
            async with client:
                await client.send_email()
