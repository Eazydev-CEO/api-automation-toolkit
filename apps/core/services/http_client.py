"""
Reusable retry + backoff HTTP engine.

This module is intentionally free of any Django view / request coupling so it
can be reused from views, management commands, scheduled jobs, Celery tasks, or
plain scripts. It wraps :mod:`requests` and always returns a structured
:class:`HttpResult` — callers never have to reason about raw exceptions.

Design goals
------------
* Deterministic, testable retry loop (the sleep function is injectable).
* Retries only on *transient* failures: connection errors, timeouts, and the
  retryable status codes (429 + 5xx). 4xx client errors fail fast.
* Exponential / linear / fixed backoff, capped so a worker can never hang.
* JSON parsing errors are captured, never raised.
"""
from __future__ import annotations

import enum
import json as json_module
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Optional

import requests

# Status codes worth retrying — transient server-side / rate-limit conditions.
RETRYABLE_STATUS_CODES = frozenset({408, 425, 429, 500, 502, 503, 504})

# Default ceiling for a single backoff sleep (seconds). Overridable via settings.
DEFAULT_MAX_BACKOFF_SECONDS = 8.0


class BackoffStrategy(str, enum.Enum):
    """Supported wait-time growth strategies between retries."""

    FIXED = "fixed"
    LINEAR = "linear"
    EXPONENTIAL = "exponential"

    @classmethod
    def coerce(cls, value: "str | BackoffStrategy | None") -> "BackoffStrategy":
        if isinstance(value, cls):
            return value
        try:
            return cls(str(value).lower())
        except (ValueError, AttributeError):
            return cls.EXPONENTIAL


@dataclass
class HttpResult:
    """Structured outcome of an HTTP call — success *or* failure."""

    ok: bool
    method: str
    url: str
    status_code: Optional[int] = None
    headers: dict = field(default_factory=dict)
    body: str = ""
    json: Any = None
    elapsed_ms: int = 0
    attempts: int = 1
    error: Optional[str] = None
    error_type: Optional[str] = None

    @property
    def is_success(self) -> bool:
        return self.ok

    @property
    def body_preview(self, limit: int = 2000) -> str:
        return self.body[:limit]

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "method": self.method,
            "url": self.url,
            "status_code": self.status_code,
            "headers": self.headers,
            "json": self.json,
            "elapsed_ms": self.elapsed_ms,
            "attempts": self.attempts,
            "error": self.error,
            "error_type": self.error_type,
        }


def _max_backoff_seconds() -> float:
    """Read the backoff ceiling from Django settings, tolerating no-Django use."""
    try:
        from django.conf import settings

        return float(getattr(settings, "TOOLKIT_MAX_BACKOFF_SECONDS", DEFAULT_MAX_BACKOFF_SECONDS))
    except Exception:
        return DEFAULT_MAX_BACKOFF_SECONDS


class RetryHttpClient:
    """
    A small, configurable HTTP client with automatic retries and backoff.

    Example
    -------
    >>> client = RetryHttpClient(base_url="https://api.example.com",
    ...                          retry_count=3, backoff_strategy="exponential")
    >>> result = client.request("GET", "/health")
    >>> result.ok, result.status_code
    (True, 200)
    """

    def __init__(
        self,
        base_url: str = "",
        *,
        default_headers: Optional[Mapping[str, str]] = None,
        auth: Any = None,
        timeout: float = 30.0,
        retry_count: int = 3,
        backoff_strategy: "str | BackoffStrategy" = BackoffStrategy.EXPONENTIAL,
        backoff_factor: float = 0.5,
        retryable_status_codes: frozenset[int] = RETRYABLE_STATUS_CODES,
        session: Optional[requests.Session] = None,
        sleep_func: Callable[[float], None] = time.sleep,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_headers = dict(default_headers or {})
        self.auth = auth
        self.timeout = float(timeout)
        # retry_count is the number of *additional* attempts after the first.
        self.retry_count = max(0, int(retry_count))
        self.backoff_strategy = BackoffStrategy.coerce(backoff_strategy)
        self.backoff_factor = max(0.0, float(backoff_factor))
        self.retryable_status_codes = retryable_status_codes
        self.session = session or requests.Session()
        self.sleep_func = sleep_func

    # ── URL handling ────────────────────────────────────────────────────────
    def build_url(self, path: str) -> str:
        if path.startswith(("http://", "https://")):
            return path
        if not self.base_url:
            return path
        return f"{self.base_url}/{path.lstrip('/')}"

    # ── Backoff computation ─────────────────────────────────────────────────
    def backoff_seconds(self, attempt_index: int) -> float:
        """
        Seconds to wait *before* the given (zero-based) retry attempt.

        attempt_index=0 is the wait before the 1st retry (i.e. after attempt 1).
        """
        factor = self.backoff_factor
        if self.backoff_strategy is BackoffStrategy.FIXED:
            delay = factor
        elif self.backoff_strategy is BackoffStrategy.LINEAR:
            delay = factor * (attempt_index + 1)
        else:  # EXPONENTIAL
            delay = factor * (2 ** attempt_index)
        return min(delay, _max_backoff_seconds())

    # ── Core request ────────────────────────────────────────────────────────
    def request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Mapping[str, Any]] = None,
        json: Any = None,
        data: Any = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> HttpResult:
        method = method.upper()
        url = self.build_url(path)
        merged_headers = {**self.default_headers, **(headers or {})}
        effective_timeout = self.timeout if timeout is None else float(timeout)

        attempts = 0
        last_error: Optional[str] = None
        last_error_type: Optional[str] = None
        total_attempts = self.retry_count + 1
        started = time.perf_counter()

        for attempt_index in range(total_attempts):
            attempts = attempt_index + 1
            try:
                response = self.session.request(
                    method,
                    url,
                    params=params,
                    json=json,
                    data=data,
                    headers=merged_headers or None,
                    auth=self.auth,
                    timeout=effective_timeout,
                )
            except requests.exceptions.Timeout as exc:
                last_error, last_error_type = str(exc) or "Request timed out", "timeout"
            except requests.exceptions.ConnectionError as exc:
                last_error, last_error_type = str(exc) or "Connection error", "connection_error"
            except requests.exceptions.RequestException as exc:
                # Non-transient request error — do not retry.
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                return HttpResult(
                    ok=False, method=method, url=url, elapsed_ms=elapsed_ms,
                    attempts=attempts, error=str(exc), error_type="request_error",
                )
            else:
                # We got an HTTP response. Decide whether to retry on its status.
                retryable = response.status_code in self.retryable_status_codes
                is_last = attempt_index == total_attempts - 1
                if retryable and not is_last:
                    last_error = f"Retryable status {response.status_code}"
                    last_error_type = "http_status"
                    self._wait(attempt_index)
                    continue
                return self._build_result(response, method, url, started, attempts)

            # A transient exception occurred — back off then retry (unless last).
            if attempt_index < total_attempts - 1:
                self._wait(attempt_index)

        # Exhausted all attempts on transient failures.
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return HttpResult(
            ok=False, method=method, url=url, elapsed_ms=elapsed_ms,
            attempts=attempts, error=last_error, error_type=last_error_type,
        )

    def _wait(self, attempt_index: int) -> None:
        delay = self.backoff_seconds(attempt_index)
        if delay > 0:
            self.sleep_func(delay)

    @staticmethod
    def _build_result(
        response: requests.Response, method: str, url: str, started: float, attempts: int
    ) -> HttpResult:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        parsed_json: Any = None
        try:
            if response.content:
                parsed_json = response.json()
        except (ValueError, json_module.JSONDecodeError):
            parsed_json = None  # Not JSON — that's fine, we keep the raw body.

        return HttpResult(
            ok=response.ok,
            method=method,
            url=url,
            status_code=response.status_code,
            headers=dict(response.headers),
            body=response.text or "",
            json=parsed_json,
            elapsed_ms=elapsed_ms,
            attempts=attempts,
            error=None if response.ok else f"HTTP {response.status_code}",
            error_type=None if response.ok else "http_status",
        )

    # ── Convenience verbs ───────────────────────────────────────────────────
    def get(self, path: str, **kwargs) -> HttpResult:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> HttpResult:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs) -> HttpResult:
        return self.request("PUT", path, **kwargs)

    def patch(self, path: str, **kwargs) -> HttpResult:
        return self.request("PATCH", path, **kwargs)

    def delete(self, path: str, **kwargs) -> HttpResult:
        return self.request("DELETE", path, **kwargs)


def build_client_from_model(api_client: Any, *, sleep_func: Callable[[float], None] = time.sleep) -> RetryHttpClient:
    """
    Construct a :class:`RetryHttpClient` from an ``ApiClient`` model instance.

    Duck-typed on purpose — this keeps ``apps.core`` free of a hard dependency
    on ``apps.integrations`` (avoids an import cycle). Any object exposing the
    expected attributes works, which also makes the function trivial to test.
    """
    headers = dict(getattr(api_client, "headers", {}) or {})
    auth = None
    auth_type = getattr(api_client, "auth_type", "none")

    if auth_type == "api_key":
        header_name = getattr(api_client, "auth_key_name", None) or "X-API-Key"
        headers[header_name] = getattr(api_client, "auth_key", "") or ""
    elif auth_type == "bearer":
        headers["Authorization"] = f"Bearer {getattr(api_client, 'auth_key', '') or ''}"
    elif auth_type == "basic":
        auth = (
            getattr(api_client, "auth_username", "") or "",
            getattr(api_client, "auth_password", "") or "",
        )

    return RetryHttpClient(
        base_url=getattr(api_client, "base_url", "") or "",
        default_headers=headers,
        auth=auth,
        timeout=getattr(api_client, "timeout", 30) or 30,
        retry_count=getattr(api_client, "retry_count", 3) or 0,
        backoff_strategy=getattr(api_client, "backoff_strategy", "exponential"),
        backoff_factor=float(getattr(api_client, "backoff_factor", 0.5) or 0.5),
        sleep_func=sleep_func,
    )
