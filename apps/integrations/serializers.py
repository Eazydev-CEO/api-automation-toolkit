"""DRF serializers for API clients and request logs."""
from rest_framework import serializers

from apps.integrations.models import ApiClient, RequestLog


class ApiClientSerializer(serializers.ModelSerializer):
    total_requests = serializers.IntegerField(read_only=True)
    success_rate = serializers.FloatField(read_only=True)

    class Meta:
        model = ApiClient
        fields = [
            "id", "name", "base_url", "auth_type", "auth_key_name",
            "headers", "timeout", "retry_count", "backoff_strategy",
            "backoff_factor", "is_active", "notes",
            "total_requests", "success_rate", "created_at", "updated_at",
        ]
        # Never expose secret material through the API.
        extra_kwargs = {
            "auth_key": {"write_only": True, "required": False},
            "auth_username": {"write_only": True, "required": False},
            "auth_password": {"write_only": True, "required": False},
        }


class RequestLogSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source="client.name", default=None, read_only=True)

    class Meta:
        model = RequestLog
        fields = [
            "id", "client", "client_name", "method", "url", "endpoint",
            "query_params", "status_code", "response_time_ms", "attempts",
            "is_success", "error_message", "created_at",
        ]
        read_only_fields = fields
