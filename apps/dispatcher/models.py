"""The idempotent dispatch event record."""
from django.db import models
from django.urls import reverse

from apps.core.models import TimeStampedModel


class DispatchStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class DispatchEvent(TimeStampedModel):
    """
    A unit of work keyed by an idempotency key.

    The unique ``idempotency_key`` is the linchpin: a second event with the same
    key is recognised as a duplicate and is never processed twice.
    """

    idempotency_key = models.CharField(max_length=255, unique=True, db_index=True)
    source_system = models.CharField(max_length=120)
    event_type = models.CharField(max_length=120, blank=True)
    payload = models.JSONField(default=dict, blank=True)

    status = models.CharField(
        max_length=20, choices=DispatchStatus.choices, default=DispatchStatus.PENDING, db_index=True
    )
    attempt_count = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Dispatch Event"

    def __str__(self) -> str:
        return f"{self.source_system}:{self.idempotency_key} [{self.status}]"

    def get_absolute_url(self) -> str:
        return reverse("dispatcher:detail", args=[self.pk])

    @property
    def is_terminal(self) -> bool:
        return self.status in {DispatchStatus.COMPLETED, DispatchStatus.FAILED}
