"""Scheduled job definitions (manual trigger now, cron/Celery-ready later)."""
from datetime import timedelta

from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.integrations.models import ApiClient, HttpMethod


class ScheduleInterval(models.TextChoices):
    MANUAL = "manual", "Manual"
    HOURLY = "hourly", "Hourly"
    DAILY = "daily", "Daily"


class JobType(models.TextChoices):
    API_CALL = "api_call", "API Call"
    HEALTH_CHECK = "health_check", "Health Check"
    SYNC = "sync", "Data Sync"


class JobStatus(models.TextChoices):
    NEVER = "never", "Never run"
    SUCCESS = "success", "Success"
    FAILED = "failed", "Failed"


class ScheduledJob(TimeStampedModel):
    """A recurring outbound call. The runner is decoupled so a scheduler
    (cron, Celery beat, APScheduler) can drive it without code changes."""

    name = models.CharField(max_length=150, unique=True)
    job_type = models.CharField(max_length=20, choices=JobType.choices, default=JobType.API_CALL)
    client = models.ForeignKey(
        ApiClient, on_delete=models.CASCADE, related_name="jobs", null=True, blank=True
    )
    endpoint = models.CharField(max_length=500, blank=True)
    method = models.CharField(max_length=10, choices=HttpMethod.choices, default=HttpMethod.GET)
    schedule = models.CharField(max_length=20, choices=ScheduleInterval.choices, default=ScheduleInterval.MANUAL)

    is_active = models.BooleanField(default=True)
    last_run = models.DateTimeField(null=True, blank=True)
    next_run = models.DateTimeField(null=True, blank=True)
    last_status = models.CharField(max_length=20, choices=JobStatus.choices, default=JobStatus.NEVER)
    last_result = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Scheduled Job"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("jobs:detail", args=[self.pk])

    def compute_next_run(self, *, from_time=None):
        """Return the next scheduled datetime (or ``None`` for manual jobs)."""
        base = from_time or timezone.now()
        if self.schedule == ScheduleInterval.HOURLY:
            return base + timedelta(hours=1)
        if self.schedule == ScheduleInterval.DAILY:
            return base + timedelta(days=1)
        return None

    @property
    def is_due(self) -> bool:
        """Whether an active, scheduled job is past its next_run time."""
        if not self.is_active or self.schedule == ScheduleInterval.MANUAL:
            return False
        return self.next_run is not None and self.next_run <= timezone.now()
