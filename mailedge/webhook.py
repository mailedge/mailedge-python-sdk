"""Webhook signature verification for MailEdge webhooks."""

from __future__ import annotations

import hashlib
import hmac
import time


def verify_signature(
    payload: bytes,
    signature: str,
    secret: str,
    tolerance: int = 300,
) -> bool:
    """Verify a MailEdge webhook signature.

    Args:
        payload: Raw request body bytes.
        signature: X-MailEdge-Signature header value.
        secret: Webhook signing secret from the dashboard.
        tolerance: Max age in seconds (default 300).

    Returns:
        True if valid, False if invalid or expired.
    """
    parts = _parse_signature(signature)
    if parts is None:
        return False

    timestamp, v1 = parts

    now = int(time.time())
    if abs(now - timestamp) > tolerance:
        return False

    signed_payload = f"{timestamp}.{payload.decode()}"
    expected = hmac.new(
        secret.encode(),
        signed_payload.encode(),
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(v1, expected)


def _parse_signature(header: str) -> tuple[int, str] | None:
    """Parse the t= and v1= components from the signature header."""
    pairs: dict[str, str] = {}
    for part in header.split(","):
        key_value = part.split("=", 1)
        if len(key_value) == 2:
            pairs[key_value[0]] = key_value[1]

    t = pairs.get("t")
    v1 = pairs.get("v1")
    if t is None or v1 is None:
        return None

    try:
        timestamp = int(t)
    except ValueError:
        return None

    return timestamp, v1
