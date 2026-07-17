"""
Idempotent dispatch layer.

The contract: calling :func:`dispatch` twice with the same ``idempotency_key``
processes the work **at most once**. The second call recognises the existing
completed (or in-flight) record and returns it without re-running the handler.

Idempotency is enforced at two levels:
  1. A DB ``unique`` constraint on ``idempotency_key`` (the source of truth).
  2. A status check so completed / in-progress events are never re-processed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.dispatcher.models import DispatchEvent, DispatchStatus

# A handler receives the event and does the real work. Raising signals failure.
Handler = Callable[[DispatchEvent], Any]


@dataclass
class DispatchOutcome:
    event: DispatchEvent
    created: bool      # a brand-new event row was inserted
    processed: bool    # the handler actually ran during this call
    duplicate: bool    # recognised as an already-handled / in-flight key

    @property
    def summary(self) -> str:
        if self.duplicate:
            return "duplicate — skipped (idempotent)"
        if self.processed and self.event.status == DispatchStatus.COMPLETED:
            return "processed — completed"
        if self.event.status == DispatchStatus.FAILED:
            return "processed — failed"
        return "recorded"


def dispatch(
    idempotency_key: str,
    source_system: str,
    *,
    event_type: str = "",
    payload: Optional[Mapping[str, Any]] = None,
    handler: Optional[Handler] = None,
    reprocess: bool = False,
) -> DispatchOutcome:
    """
    Insert-or-fetch the event by key, then process it exactly once.

    Returns a :class:`DispatchOutcome` describing what happened.
    """
    payload = dict(payload or {})

    # Step 1 — atomic insert-or-fetch. The unique constraint makes this race-safe:
    # if two workers race, exactly one INSERT wins and the loser reads the row.
    try:
        with transaction.atomic():
            event = DispatchEvent.objects.create(
                idempotency_key=idempotency_key,
                source_system=source_system,
                event_type=event_type,
                payload=payload,
                status=DispatchStatus.PENDING,
            )
            created = True
    except IntegrityError:
        event = DispatchEvent.objects.get(idempotency_key=idempotency_key)
        created = False

    # Step 2 — duplicate guard. A completed key is a no-op; an in-flight key is
    # left for the worker already handling it.
    if not reprocess and event.status in {DispatchStatus.COMPLETED, DispatchStatus.PROCESSING}:
        return DispatchOutcome(event=event, created=False, processed=False, duplicate=True)

    # Step 3 — process exactly once.
    _run_handler(event, handler)
    return DispatchOutcome(event=event, created=created, processed=True, duplicate=False)


def reprocess_event(event: DispatchEvent, handler: Optional[Handler] = None) -> DispatchOutcome:
    """Force a (usually failed) event through the handler again."""
    _run_handler(event, handler)
    return DispatchOutcome(event=event, created=False, processed=True, duplicate=False)


def _run_handler(event: DispatchEvent, handler: Optional[Handler]) -> None:
    """Transition the event through PROCESSING → COMPLETED/FAILED once."""
    event.status = DispatchStatus.PROCESSING
    event.attempt_count += 1
    event.save(update_fields=["status", "attempt_count", "updated_at"])

    try:
        if handler is not None:
            handler(event)
    except Exception as exc:  # noqa: BLE001 - we deliberately record any failure
        event.status = DispatchStatus.FAILED
        event.last_error = str(exc)
        event.save(update_fields=["status", "last_error", "updated_at"])
        return

    event.status = DispatchStatus.COMPLETED
    event.last_error = ""
    event.processed_at = timezone.now()
    event.save(update_fields=["status", "last_error", "processed_at", "updated_at"])
