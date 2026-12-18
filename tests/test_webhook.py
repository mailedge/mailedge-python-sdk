"""Tests for webhook signature verification."""

import hashlib
import hmac
import time

from mailedge.webhook import verify_signature


def _sign(payload: str, secret: str, timestamp: int) -> str:
    signed = f"{timestamp}.{payload}"
    sig = hmac.new(secret.encode(), signed.encode(), hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={sig}"


class TestVerifySignature:
    def test_valid_signature(self) -> None:
        payload = '{"type":"delivered"}'
        secret = "test-secret"
        ts = int(time.time())
        sig = _sign(payload, secret, ts)
        assert verify_signature(payload.encode(), sig, secret) is True

    def test_tampered_payload(self) -> None:
        payload = '{"type":"delivered"}'
        secret = "test-secret"
        ts = int(time.time())
        sig = _sign(payload, secret, ts)
        assert verify_signature(b'{"type":"bounced"}', sig, secret) is False

    def test_wrong_secret(self) -> None:
        payload = '{"type":"delivered"}'
        ts = int(time.time())
        sig = _sign(payload, "correct-secret", ts)
        assert verify_signature(payload.encode(), sig, "wrong-secret") is False

    def test_expired_timestamp(self) -> None:
        payload = '{"type":"delivered"}'
        secret = "test-secret"
        old_ts = int(time.time()) - 600
        sig = _sign(payload, secret, old_ts)
        assert verify_signature(payload.encode(), sig, secret, tolerance=300) is False

    def test_custom_tolerance_allows_old(self) -> None:
        payload = '{"type":"delivered"}'
        secret = "test-secret"
        old_ts = int(time.time()) - 600
        sig = _sign(payload, secret, old_ts)
        assert verify_signature(payload.encode(), sig, secret, tolerance=9999) is True

    def test_missing_t_component(self) -> None:
        assert verify_signature(b"test", "v1=abc", "secret") is False

    def test_missing_v1_component(self) -> None:
        assert verify_signature(b"test", "t=12345", "secret") is False

    def test_malformed_signature(self) -> None:
        assert verify_signature(b"test", "garbage", "secret") is False

    def test_non_numeric_timestamp(self) -> None:
        assert verify_signature(b"test", "t=abc,v1=def", "secret") is False
