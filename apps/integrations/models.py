"""API client definitions and the request log they produce."""
from django.db import models
from django.urls import reverse

from apps.core.models import TimeStampedModel


class AuthType(models.TextChoices):
    NONE = "none", "None"
    API_KEY = "api_key", "API Key"
    BEARER = "bearer", "Bearer Token"
    BASIC = "basic", "Basic Auth"


class BackoffStrategyChoices(models.TextChoices):
    FIXED = "fixed", "Fixed"
    LINEAR = "linear", "Linear"
    EXPONENTIAL = "exponential", "Exponential"


class HttpMethod(models.TextChoices):
    GET = "GET", "GET"
    POST = "POST", "POST"
    PUT = "PUT", "PUT"
    PATCH = "PATCH", "PATCH"
    DELETE = "DELETE", "DELETE"


class ApiClient(TimeStampedModel):
    """A reusable, typed HTTP client definition (auth + retry policy)."""

    name = models.CharField(max_length=120, unique=True)
    base_url = models.URLField(max_length=500)
    auth_type = models.CharField(max_length=20, choices=AuthType.choices, default=AuthType.NONE)

    # API-key / bearer secret material.
    auth_key = models.CharField(max_length=500, blank=True, help_text="API key or bearer token value.")
    auth_key_name = models.CharField(
        max_length=100, blank=True, default="X-API-Key",
        help_text="Header name used when auth type is API Key.",
    )
    # Basic-auth credentials.
    auth_username = models.CharField(max_length=200, blank=True)
    auth_password = models.CharField(max_length=200, blank=True)

    headers = models.JSONField(default=dict, blank=True, help_text="Default headers merged into every request.")
    timeout = models.PositiveIntegerField(default=30, help_text="Per-request timeout in seconds.")
    retry_count = models.PositiveIntegerField(default=3, help_text="Extra attempts after the first on transient failures.")
    backoff_strategy = models.CharField(
        max_length=20, choices=BackoffStrategyChoices.choices, default=BackoffStrategyChoices.EXPONENTIAL
    )
    backoff_factor = models.FloatField(default=0.5, help_text="Base wait in seconds; grows per the backoff strategy.")

    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "API Client"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("integrations:client_detail", args=[self.pk])

    # ── Convenience stats (used by the dashboard / detail page) ──────────────
    @property
    def total_requests(self) -> int:
        return self.request_logs.count()

    @property
    def success_count(self) -> int:
        return self.request_logs.filter(is_success=True).count()

    @property
    def failure_count(self) -> int:
        return self.request_logs.filter(is_success=False).count()

    @property
    def success_rate(self) -> float:
        total = self.total_requests
        return round((self.success_count / total) * 100, 1) if total else 0.0


class RequestLog(TimeStampedModel):
    """A single outbound request + its response, captured for auditing."""

    client = models.ForeignKey(
        ApiClient, on_delete=models.SET_NULL, null=True, blank=True, related_name="request_logs"
    )
    method = models.CharField(max_length=10, choices=HttpMethod.choices, default=HttpMethod.GET)
    url = models.URLField(max_length=1000)
    endpoint = models.CharField(max_length=500, blank=True)

    query_params = models.JSONField(default=dict, blank=True)
    request_headers = models.JSONField(default=dict, blank=True)
    request_payload = models.TextField(blank=True)

    status_code = models.PositiveIntegerField(null=True, blank=True)
    response_headers = models.JSONField(default=dict, blank=True)
    response_body = models.TextField(blank=True, help_text="Truncated response body preview.")
    response_time_ms = models.PositiveIntegerField(default=0)
    attempts = models.PositiveIntegerField(default=1)

    is_success = models.BooleanField(default=False, db_index=True)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Request Log"
        indexes = [
            models.Index(fields=["method"]),
            models.Index(fields=["status_code"]),
            models.Index(fields=["is_success", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.method} {self.url} → {self.status_code or 'ERR'}"

    def get_absolute_url(self) -> str:
        return reverse("integrations:log_detail", args=[self.pk])

    @property
    def status_class(self) -> str:
        if self.status_code is None:
            return "danger"
        if 200 <= self.status_code < 300:
            return "success"
        if 400 <= self.status_code < 500:
            return "warning"
        return "danger"
