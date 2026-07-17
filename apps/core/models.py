"""Shared abstract models used across the toolkit apps."""
from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base adding self-managing ``created_at`` / ``updated_at``."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]
