"""DRF viewset for dispatch events, including an idempotent dispatch action."""
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.dispatcher.models import DispatchEvent
from apps.dispatcher.serializers import DispatchCreateSerializer, DispatchEventSerializer
from apps.dispatcher.services import dispatch


@extend_schema(tags=["Dispatch Events"])
class DispatchEventViewSet(viewsets.ReadOnlyModelViewSet):
    """Read dispatch records; use the ``dispatch`` action to submit work."""

    queryset = DispatchEvent.objects.all()
    serializer_class = DispatchEventSerializer
    search_fields = ["idempotency_key", "source_system", "event_type"]
    ordering_fields = ["created_at", "attempt_count"]

    def get_queryset(self):
        qs = super().get_queryset()
        if (state := self.request.query_params.get("status")):
            qs = qs.filter(status=state)
        return qs

    @extend_schema(
        tags=["Dispatch Events"],
        request=DispatchCreateSerializer,
        responses=DispatchEventSerializer,
        description="Idempotently dispatch an event. Re-sending the same "
        "`idempotency_key` returns the existing record without reprocessing.",
    )
    @action(detail=False, methods=["post"], url_path="dispatch")
    def submit(self, request):
        serializer = DispatchCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        outcome = dispatch(
            data["idempotency_key"],
            data["source_system"],
            event_type=data.get("event_type", ""),
            payload=data.get("payload") or {},
        )
        body = DispatchEventSerializer(outcome.event).data
        body["duplicate"] = outcome.duplicate
        body["outcome"] = outcome.summary
        http_status = status.HTTP_200_OK if outcome.duplicate else status.HTTP_201_CREATED
        return Response(body, status=http_status)
