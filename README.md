# mailedge

Official Python SDK for the [MailEdge](https://mailedge.app) transactional email API.

- **Async-first** with synchronous wrapper
- **Pydantic v2** models for type safety
- **httpx** for reliable HTTP with connection pooling

## Installation

```bash
pip install mailedge
// or
uv add mailedge
```

## Quick Start

```python
from mailedge import MailEdge

client = MailEdge(api_key="me_live_...")

result = client.send_email(
    **{
        "from": "hello@yourdomain.com",
        "to": ["user@example.com"],
        "subject": "Welcome aboard!",
        "html": "<h1>Welcome!</h1><p>Thanks for signing up.</p>",
    }
)
print(f"Email queued: {result['id']}")
```

## Async Usage

```python
import asyncio
from mailedge import AsyncMailEdge

async def main():
    async with AsyncMailEdge(api_key="me_live_...") as client:
        result = await client.send_email(
            **{
                "from": "hello@yourdomain.com",
                "to": ["user@example.com"],
                "subject": "Hello!",
                "html": "<h1>Hi there</h1>",
            }
        )
        print(result)

asyncio.run(main())
```

## Configuration

```python
client = MailEdge(
    api_key="me_live_...",        # Required
    base_url="https://api.mailedge.app",  # Optional
    timeout=30.0,                 # Optional (seconds)
)
```

## Emails

```python
# Send
result = client.send_email(**{"from": "a@b.com", "to": ["c@d.com"], "subject": "Hi", "html": "<p>Hi</p>"})

# Get with delivery events
email = client.get_email("eml_abc123")
print(email.status, email.events)

# List with filters
emails = client.list_emails(status="delivered", page=1, per_page=50)
```

## Domains

```python
# Add and get DNS records
domain = client.add_domain("example.com")
for record in domain.dns_records:
    print(f"{record.type}  {record.name}  {record.value}")

# Verify DNS
verified = client.verify_domain(domain.id)

# List
domains = client.list_domains()
```

## API Keys

```python
# Create (key shown once)
key = client.create_api_key("production", permissions="send")
print(f"Store this: {key['key']}")

# List
keys = client.list_api_keys()

# Revoke
client.revoke_api_key("key_abc123")
```

## Webhooks

```python
# Register
webhook = client.register_webhook(
    url="https://yourapp.com/webhooks",
    events=["delivered", "bounced"],
)
print(f"Signing secret: {webhook.secret}")

# List & delete
webhooks = client.list_webhooks()
client.delete_webhook("whk_abc123")
```

## Suppressions

```python
client.add_suppression("bounce@example.com", reason="bounce")
client.remove_suppression("bounce@example.com")
is_suppressed = client.check_suppression("bounce@example.com")
```

## Webhook Verification

### FastAPI

```python
from fastapi import Request, HTTPException
from mailedge import verify_signature

@app.post("/webhooks/mailedge")
async def handle_webhook(request: Request):
    payload = await request.body()
    signature = request.headers.get("x-mailedge-signature", "")

    if not verify_signature(
        payload=payload,
        signature=signature,
        secret="your-webhook-secret",
    ):
        raise HTTPException(status_code=401, detail="Invalid signature")

    data = await request.json()
    print(f"Event: {data['type']}")
    return {"ok": True}
```

### Django

```python
from django.http import JsonResponse, HttpResponseForbidden
from mailedge import verify_signature

def webhook_view(request):
    if not verify_signature(
        payload=request.body,
        signature=request.headers.get("X-MailEdge-Signature", ""),
        secret="your-webhook-secret",
    ):
        return HttpResponseForbidden("Invalid signature")

    import json
    data = json.loads(request.body)
    print(f"Event: {data['type']}")
    return JsonResponse({"ok": True})
```

## Error Handling

```python
from mailedge import MailEdge, AuthError, ValidationError, RateLimitError

client = MailEdge(api_key="me_live_...")

try:
    client.send_email(**{"from": "a@b.com", "to": ["c@d.com"], "subject": "Hi", "html": "<p>Hi</p>"})
except AuthError:
    print("Invalid API key")
except ValidationError as e:
    print(f"Validation failed: {e}")
except RateLimitError as e:
    print(f"Rate limited, retry after {e.retry_after}s")
```

## Requirements

- Python >= 3.13
- httpx >= 0.27
- pydantic >= 2.10

## Development

You need [uv](https://docs.astral.sh/uv/) (it installs Python 3.13).

```bash
uv sync
uv run pytest -q
```

Issues and pull requests are welcome. To release, bump `version` in `pyproject.toml` and
`SDK_VERSION` in `mailedge/_http.py`, merge to `main`, then push a tag:
`git tag vX.Y.Z && git push origin vX.Y.Z`. The release workflow publishes to PyPI through
trusted publishing and creates the GitHub Release.

## License

[MIT](./LICENSE). The SDK is open source; the MailEdge server it talks to is free to
self-host under the [MailEdge License](https://docs.mailedge.app/docs/license).
