"""
Webhook ingestion service.

Takes the raw request body + headers and produces a persisted, verified
:class:`WebhookEvent`. Keeping this out of the view means the exact same code
path is exercised by tests and by the live endpoint.
"""
from __future__ import annotations

import json
from typing import Mapping, Optional

from apps.core.services import verify_signature
from apps.webhooks.models import VerificationResult, WebhookEvent, WebhookProvider


def _header_lookup(headers: Mapping[str, str], name: str) -> Optional[str]:
    """Case-insensitive header lookup (webhook providers vary on casing)."""
    if not name:
        return None
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target:
            return value
    return None


def _guess_event_type(raw_payload: str) -> str:
    """Best-effort extraction of a human-friendly event type from the body."""
    try:
        data = json.loads(raw_payload)
    except (ValueError, TypeError):
        return ""
    if not isinstance(data, dict):
        return ""
    for key in ("type", "event", "event_type", "subscriptionType", "MessageStatus"):
        if key in data and isinstance(data[key], (str, int)):
            return str(data[key])[:200]
    return ""


def ingest_webhook(
    provider_slug: str,
    body: bytes,
    headers: Mapping[str, str],
    *,
    remote_addr: str = "",
) -> WebhookEvent:
    """
    Verify and store an inbound webhook. Always returns a saved event so there
    is a durable audit record even for rejected/forged deliveries.
    """
    raw_payload = body.decode("utf-8", errors="replace") if isinstance(body, (bytes, bytearray)) else str(body)
    provider = WebhookProvider.objects.filter(slug=provider_slug).first()

    signature_valid = False
    if provider is None:
        result = VerificationResult.UNKNOWN
    elif not provider.is_active:
        result = VerificationResult.INACTIVE
    else:
        provided = _header_lookup(headers, provider.signature_header)
        if not provided:
            result = VerificationResult.MISSING
        else:
            signature_valid = verify_signature(
                provider.secret_key, body, provided, algorithm=provider.algorithm
            )
            result = VerificationResult.VALID if signature_valid else VerificationResult.INVALID

    event = WebhookEvent.objects.create(
        provider=provider,
        provider_slug=provider_slug,
        event_type=_guess_event_type(raw_payload),
        raw_payload=raw_payload[:20000],
        headers={k: v for k, v in headers.items()},
        remote_addr=remote_addr,
        signature_valid=signature_valid,
        verification_result=result,
    )
    return event
