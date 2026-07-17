"""Inbound webhook providers and the (verified) events they deliver."""
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import TimeStampedModel


class HashAlgorithm(models.TextChoices):
    SHA256 = "sha256", "SHA-256"
    SHA1 = "sha1", "SHA-1"
    SHA512 = "sha512", "SHA-512"


class VerificationResult(models.TextChoices):
    VALID = "valid", "Valid signature"
    INVALID = "invalid", "Invalid signature"
    MISSING = "missing", "No signature provided"
    INACTIVE = "inactive", "Provider inactive"
    UNKNOWN = "unknown", "Unknown provider"


class WebhookProvider(TimeStampedModel):
    """A configured source that sends us signed webhooks."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    secret_key = models.CharField(max_length=500, help_text="Shared HMAC signing secret.")
    signature_header = models.CharField(
        max_length=120, default="X-Signature",
        help_text="Request header the provider puts the signature in.",
    )
    algorithm = models.CharField(max_length=10, choices=HashAlgorithm.choices, default=HashAlgorithm.SHA256)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Webhook Provider"

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "provider"
            slug, counter = base, 2
            while WebhookProvider.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        return reverse("webhooks:provider_detail", args=[self.pk])

    @property
    def receive_path(self) -> str:
        return reverse("webhooks:receive", args=[self.slug])

    @property
    def event_count(self) -> int:
        return self.events.count()


class WebhookEvent(TimeStampedModel):
    """A single received webhook payload + its verification outcome."""

    provider = models.ForeignKey(
        WebhookProvider, on_delete=models.SET_NULL, null=True, blank=True, related_name="events"
    )
    provider_slug = models.CharField(max_length=140, blank=True, help_text="Slug captured at receive time.")
    event_type = models.CharField(max_length=200, blank=True)
    raw_payload = models.TextField(blank=True)
    headers = models.JSONField(default=dict, blank=True)
    remote_addr = models.CharField(max_length=64, blank=True)

    signature_valid = models.BooleanField(default=False, db_index=True)
    verification_result = models.CharField(
        max_length=20, choices=VerificationResult.choices, default=VerificationResult.UNKNOWN
    )
    is_processed = models.BooleanField(default=False, db_index=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Webhook Event"
        indexes = [
            models.Index(fields=["signature_valid", "created_at"]),
            models.Index(fields=["is_processed"]),
        ]

    def __str__(self) -> str:
        label = self.event_type or "event"
        return f"{self.provider_slug or 'unknown'}:{label} ({self.verification_result})"

    def get_absolute_url(self) -> str:
        return reverse("webhooks:event_detail", args=[self.pk])
