"""
Execution + logging bridge between the reusable retry engine and the ORM.

Views and jobs call :func:`execute_and_log`; they never talk to ``requests``
directly. That keeps the transport concern (retries, backoff, timeouts) in one
tested place and guarantees every outbound call is recorded identically.
"""
from __future__ import annotations

import time
from typing import Any, Mapping, Optional

from apps.core.services import build_client_from_model
from apps.integrations.models import ApiClient, RequestLog

# Response bodies can be huge; we only keep a preview in the log.
BODY_PREVIEW_LIMIT = 5000


def execute_and_log(
    client: ApiClient,
    method: str,
    endpoint: str,
    *,
    params: Optional[Mapping[str, Any]] = None,
    json_body: Any = None,
    headers: Optional[Mapping[str, str]] = None,
    sleep_func=time.sleep,
) -> tuple[RequestLog, Any]:
    """
    Run a request through ``client``'s retry policy and persist a RequestLog.

    Returns ``(request_log, http_result)``.
    """
    http_client = build_client_from_model(client, sleep_func=sleep_func)
    result = http_client.request(
        method,
        endpoint,
        params=params or None,
        json=json_body,
        headers=headers or None,
    )

    log = RequestLog.objects.create(
        client=client,
        method=method.upper(),
        url=result.url,
        endpoint=endpoint,
        query_params=dict(params or {}),
        request_headers=dict(headers or {}),
        request_payload="" if json_body is None else _safe_json(json_body),
        status_code=result.status_code,
        response_headers=result.headers,
        response_body=(result.body or "")[:BODY_PREVIEW_LIMIT],
        response_time_ms=result.elapsed_ms,
        attempts=result.attempts,
        is_success=result.ok,
        error_message=result.error or "",
    )
    return log, result


def _safe_json(value: Any) -> str:
    import json

    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return str(value)
