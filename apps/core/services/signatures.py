"""
Webhook signature verification helpers.

Providers (Stripe, GitHub, Shopify, Paystack, …) sign webhook bodies with an
HMAC of the raw request body using a shared secret. Verifying that signature is
the single most important security control for an inbound webhook — without it
anyone who knows your URL can forge events.

These helpers are deliberately tiny and constant-time.
"""
from __future__ import annotations

import hashlib
import hmac
from typing import Union

SUPPORTED_ALGORITHMS = ("sha256", "sha1", "sha512")

BytesLike = Union[str, bytes]


def _to_bytes(value: BytesLike) -> bytes:
    return value.encode("utf-8") if isinstance(value, str) else value


def compute_signature(secret: BytesLike, body: BytesLike, algorithm: str = "sha256") -> str:
    """Return the hex HMAC signature of ``body`` using ``secret``."""
    algorithm = (algorithm or "sha256").lower()
    if algorithm not in SUPPORTED_ALGORITHMS:
        raise ValueError(f"Unsupported hash algorithm: {algorithm!r}")
    digestmod = getattr(hashlib, algorithm)
    return hmac.new(_to_bytes(secret), _to_bytes(body), digestmod).hexdigest()


def _normalize(candidate: str) -> str:
    """
    Strip common provider prefixes so ``sha256=abc`` and ``abc`` both compare.
    Also tolerates leading/trailing whitespace and case.
    """
    candidate = (candidate or "").strip()
    if "=" in candidate:
        prefix, _, rest = candidate.partition("=")
        if prefix.lower() in SUPPORTED_ALGORITHMS:
            candidate = rest
    return candidate.lower()


def verify_signature(
    secret: BytesLike,
    body: BytesLike,
    provided_signature: str,
    algorithm: str = "sha256",
) -> bool:
    """
    Constant-time check that ``provided_signature`` matches an HMAC of ``body``.

    Accepts either a bare hex digest or a ``<algo>=<hex>`` prefixed value, which
    covers the common provider conventions. Returns ``False`` on any bad input
    rather than raising, so callers can treat it as a simple boolean gate.
    """
    if not provided_signature:
        return False
    try:
        expected = compute_signature(secret, body, algorithm)
    except ValueError:
        return False
    return hmac.compare_digest(expected, _normalize(provided_signature))
