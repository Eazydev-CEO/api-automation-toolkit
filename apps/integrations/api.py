"""DRF viewsets for API clients and request logs."""
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.integrations.models import ApiClient, RequestLog
from apps.integrations.serializers import ApiClientSerializer, RequestLogSerializer


@extend_schema(tags=["API Clients"])
class ApiClientViewSet(viewsets.ModelViewSet):
    """CRUD for reusable HTTP client definitions."""

    queryset = ApiClient.objects.all().order_by("name")
    serializer_class = ApiClientSerializer
    search_fields = ["name", "base_url", "notes"]
    ordering_fields = ["name", "created_at"]

    @extend_schema(tags=["API Clients"], responses=RequestLogSerializer(many=True))
    @action(detail=True, methods=["get"])
    def logs(self, request, pk=None):
        """Recent request logs for this client."""
        client = self.get_object()
        logs = client.request_logs.all()[:50]
        return Response(RequestLogSerializer(logs, many=True).data)


@extend_schema(tags=["Request Logs"])
class RequestLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only history of outbound requests (immutable audit trail)."""

    queryset = RequestLog.objects.select_related("client").all()
    serializer_class = RequestLogSerializer
    search_fields = ["url", "endpoint", "error_message"]
    ordering_fields = ["created_at", "response_time_ms", "status_code"]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        if (client_id := params.get("client")):
            qs = qs.filter(client_id=client_id)
        if (method := params.get("method")):
            qs = qs.filter(method=method.upper())
        if (success := params.get("success")) in {"true", "false"}:
            qs = qs.filter(is_success=(success == "true"))
        if (status_code := params.get("status_code")):
            qs = qs.filter(status_code=status_code)
        return qs
