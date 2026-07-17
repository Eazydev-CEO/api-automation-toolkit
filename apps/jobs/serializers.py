"""DRF serializer for scheduled jobs."""
from rest_framework import serializers

from apps.jobs.models import ScheduledJob


class ScheduledJobSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source="client.name", default=None, read_only=True)
    is_due = serializers.BooleanField(read_only=True)

    class Meta:
        model = ScheduledJob
        fields = [
            "id", "name", "job_type", "client", "client_name", "endpoint",
            "method", "schedule", "is_active", "last_run", "next_run",
            "last_status", "last_result", "is_due", "created_at",
        ]
        read_only_fields = ["last_run", "next_run", "last_status", "last_result", "created_at"]
