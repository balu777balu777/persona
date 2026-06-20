# API Authentication & Troubleshooting Guide

## Overview
This guide covers the most common API authentication failures and how to resolve them for our SaaS platform.

---

## 1. Bearer Token Authentication

All API calls must include a valid Bearer token in the `Authorization` header:

```
Authorization: Bearer <your_api_token>
```

**Common header mistakes:**
- Missing `Bearer ` prefix (note the trailing space)
- Sending an expired token (tokens expire after 24 hours by default)
- Whitespace or newline characters embedded in the token string

---

## 2. HTTP 401 Unauthorized Error

A `401 Unauthorized` response means the server rejected the provided credentials.

**Root causes:**
1. **Expired token** — Tokens are valid for 24 hours. Regenerate via the Developer Dashboard → API Keys → Rotate Key.
2. **Wrong environment** — Staging tokens cannot be used in production and vice versa.
3. **Revoked key** — An admin may have disabled the key due to inactivity or a security event.
4. **Rate limit exceeded** — After 5 failed auth attempts in 1 minute, the key is temporarily locked for 15 minutes.

**Resolution steps:**
1. Log in to the Developer Dashboard.
2. Navigate to **Settings → API Keys**.
3. Check the key's status (Active / Expired / Revoked).
4. If expired, click **Rotate Key** to generate a fresh token.
5. Update your integration to use the new token.
6. Re-run your API call and confirm a `200 OK` response.

---

## 3. HTTP 403 Forbidden Error

A `403 Forbidden` response indicates the token is valid but lacks the required permissions.

**Resolution:**
- Verify the token's scope includes the endpoint you are calling.
- Tokens can be scoped to `read`, `write`, or `admin`. Check under **API Keys → Permissions**.
- If permission changes are needed, contact your account administrator.

---

## 4. Rate Limiting (HTTP 429)

The API enforces the following rate limits:
- **Free tier:** 100 requests per minute
- **Pro tier:** 1,000 requests per minute
- **Enterprise tier:** Custom limits negotiated in SLA

When a `429 Too Many Requests` error is returned:
- The response header `Retry-After` indicates how many seconds to wait.
- Implement exponential backoff in your integration.

**Example Python backoff snippet:**
```python
import time
import requests

def call_api_with_backoff(url, headers, max_retries=5):
    for attempt in range(max_retries):
        response = requests.get(url, headers=headers)
        if response.status_code != 429:
            return response
        wait = (2 ** attempt) + 0.5
        time.sleep(wait)
    return response
```

---

## 5. Webhook Signature Verification

All incoming webhooks include a signature header `X-Signature-256`. Verify it as follows:

```python
import hmac, hashlib

def verify_webhook(payload_body: bytes, secret: str, signature_header: str) -> bool:
    expected = "sha256=" + hmac.new(
        secret.encode(), payload_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature_header)
```

Failing to verify webhook signatures is a security risk. Always validate before processing payloads.

---

## 6. API Key Best Practices

- Store keys in environment variables, never in source code.
- Rotate keys every 90 days.
- Use separate keys for development, staging, and production.
- Set IP allow-lists on production keys via the dashboard.
- Monitor key usage in **Dashboard → Analytics → API Activity**.
