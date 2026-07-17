"""DRF serializers for webhook providers and events."""
from rest_framework import serializers

from apps.webhooks.models import WebhookEvent, WebhookProvider


class WebhookProviderSerializer(serializers.ModelSerializer):
    event_count = serializers.IntegerField(read_only=True)
    receive_path = serializers.CharField(read_only=True)

    class Meta:
        model = WebhookProvider
        fields = [
            "id", "name", "slug", "signature_header", "algorithm",
            "is_active", "notes", "event_count", "receive_path",
            "created_at", "updated_at",
        ]
        # The signing secret is write-only — never leak it through the API.
        extra_kwargs = {"secret_key": {"write_only": True}}


class WebhookEventSerializer(serializers.ModelSerializer):
    provider_name = serializers.CharField(source="provider.name", default=None, read_only=True)

    class Meta:
        model = WebhookEvent
        fields = [
            "id", "provider", "provider_name", "provider_slug", "event_type",
            "signature_valid", "verification_result", "is_processed",
            "processed_at", "remote_addr", "created_at",
        ]
        read_only_fields = fields
