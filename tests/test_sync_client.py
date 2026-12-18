"""Tests for the synchronous MailEdge client."""

import httpx
import respx
import pytest

from mailedge.client import MailEdge
from mailedge.models import AuthError

BASE = "https://api.mailedge.app"


@pytest.fixture
def mock_api():
    with respx.mock(base_url=BASE) as rsp:
        yield rsp


class TestSyncEmails:
    def test_send_email(self, mock_api) -> None:
        mock_api.post("/v1/emails").mock(
            return_value=httpx.Response(
                202,
                json={"success": True, "data": {"id": "eml_1", "status": "queued"}},
            )
        )
        client = MailEdge(api_key="me_live_test")
        result = client.send_email(
            **{"from": "a@b.com", "to": ["c@d.com"], "subject": "Hi", "html": "<p>Hi</p>"}
        )
        assert result["id"] == "eml_1"

    def test_get_email(self, mock_api) -> None:
        mock_api.get("/v1/emails/eml_1").mock(
            return_value=httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "id": "eml_1", "team_id": "t1", "from_address": "a@b.com",
                        "to_addresses": ["c@d.com"], "subject": "Hi", "status": "delivered",
                        "provider": "ses", "created_at": 1000, "events": [],
                    },
                },
            )
        )
        client = MailEdge(api_key="me_live_test")
        email = client.get_email("eml_1")
        assert email.status == "delivered"
        assert email.provider == "ses"

    def test_list_emails(self, mock_api) -> None:
        mock_api.get("/v1/emails").mock(
            return_value=httpx.Response(
                200,
                json={"success": True, "data": [], "meta": {"page": 1, "per_page": 50, "total": 0}},
            )
        )
        client = MailEdge(api_key="me_live_test")
        emails = client.list_emails()
        assert emails == []


class TestSyncDomains:
    def test_add_domain(self, mock_api) -> None:
        mock_api.post("/v1/domains").mock(
            return_value=httpx.Response(
                201,
                json={
                    "success": True,
                    "data": {
                        "id": "dom_1", "team_id": "t1", "domain": "test.com",
                        "status": "pending", "spf_verified": False, "dkim_verified": False,
                        "dmarc_verified": False, "verified_at": None, "created_at": 1000,
                        "dns_records": [{"type": "TXT", "name": "@", "value": "spf"}],
                    },
                },
            )
        )
        client = MailEdge(api_key="me_live_test")
        domain = client.add_domain("test.com")
        assert domain.domain == "test.com"
        assert len(domain.dns_records) == 1

    def test_list_domains(self, mock_api) -> None:
        mock_api.get("/v1/domains").mock(
            return_value=httpx.Response(200, json={"success": True, "data": []}),
        )
        client = MailEdge(api_key="me_live_test")
        assert client.list_domains() == []


class TestSyncApiKeys:
    def test_create_api_key(self, mock_api) -> None:
        mock_api.post("/v1/api-keys").mock(
            return_value=httpx.Response(
                201,
                json={
                    "success": True,
                    "data": {
                        "id": "key_1", "name": "test", "key": "me_live_xxx",
                        "prefix": "me_live_xx", "permissions": "full", "created_at": 1000,
                    },
                },
            )
        )
        client = MailEdge(api_key="me_live_test")
        key = client.create_api_key("test", "full")
        assert key["key"] == "me_live_xxx"

    def test_revoke_api_key(self, mock_api) -> None:
        mock_api.delete("/v1/api-keys/key_1").mock(
            return_value=httpx.Response(200, json={"success": True, "data": {"deleted": True}}),
        )
        client = MailEdge(api_key="me_live_test")
        client.revoke_api_key("key_1")


class TestSyncWebhooks:
    def test_register_webhook(self, mock_api) -> None:
        mock_api.post("/v1/webhooks").mock(
            return_value=httpx.Response(
                201,
                json={
                    "success": True,
                    "data": {
                        "id": "whk_1", "team_id": "t1", "url": "https://example.com/hook",
                        "events": ["delivered"], "secret": "sec_123",
                        "enabled": True, "created_at": 1000,
                    },
                },
            )
        )
        client = MailEdge(api_key="me_live_test")
        wh = client.register_webhook("https://example.com/hook", ["delivered"])
        assert wh.secret == "sec_123"

    def test_list_webhooks(self, mock_api) -> None:
        mock_api.get("/v1/webhooks").mock(
            return_value=httpx.Response(200, json={"success": True, "data": []}),
        )
        client = MailEdge(api_key="me_live_test")
        assert client.list_webhooks() == []


class TestSyncSuppressions:
    def test_add_suppression(self, mock_api) -> None:
        mock_api.post("/v1/suppressions").mock(
            return_value=httpx.Response(201, json={"success": True, "data": {}}),
        )
        client = MailEdge(api_key="me_live_test")
        client.add_suppression("test@example.com")

    def test_remove_suppression(self, mock_api) -> None:
        mock_api.delete(url__regex=r"/v1/suppressions/").mock(
            return_value=httpx.Response(200, json={"success": True, "data": {"deleted": True}}),
        )
        client = MailEdge(api_key="me_live_test")
        client.remove_suppression("test@example.com")


class TestSyncErrors:
    def test_auth_error_raises(self, mock_api) -> None:
        mock_api.get("/v1/domains").mock(
            return_value=httpx.Response(
                401, json={"success": False, "error": {"code": "INVALID_API_KEY", "message": "Bad"}},
            )
        )
        client = MailEdge(api_key="me_live_bad")
        with pytest.raises(AuthError):
            client.list_domains()
