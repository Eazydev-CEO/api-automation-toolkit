"""DRF serializers for dispatch events."""
from rest_framework import serializers

from apps.dispatcher.models import DispatchEvent


class DispatchEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = DispatchEvent
        fields = [
            "id", "idempotency_key", "source_system", "event_type", "payload",
            "status", "attempt_count", "last_error", "processed_at", "created_at",
        ]
        read_only_fields = ["status", "attempt_count", "last_error", "processed_at", "created_at"]


class DispatchCreateSerializer(serializers.Serializer):
    """Input serializer for the idempotent dispatch action."""

    idempotency_key = serializers.CharField(max_length=255)
    source_system = serializers.CharField(max_length=120)
    event_type = serializers.CharField(max_length=120, required=False, allow_blank=True)
    payload = serializers.JSONField(required=False)
