"""DRF viewsets for webhook providers and events."""
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.webhooks.models import WebhookEvent, WebhookProvider
from apps.webhooks.serializers import WebhookEventSerializer, WebhookProviderSerializer


@extend_schema(tags=["Webhook Providers"])
class WebhookProviderViewSet(viewsets.ModelViewSet):
    queryset = WebhookProvider.objects.all()
    serializer_class = WebhookProviderSerializer
    search_fields = ["name", "notes"]
    ordering_fields = ["name", "created_at"]


@extend_schema(tags=["Webhook Events"])
class WebhookEventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WebhookEvent.objects.select_related("provider").all()
    serializer_class = WebhookEventSerializer
    search_fields = ["event_type", "provider_slug"]
    ordering_fields = ["created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        if (provider := params.get("provider")):
            qs = qs.filter(provider_id=provider)
        if (result := params.get("result")):
            qs = qs.filter(verification_result=result)
        if (valid := params.get("valid")) in {"true", "false"}:
            qs = qs.filter(signature_valid=(valid == "true"))
        return qs

    @extend_schema(tags=["Webhook Events"], request=None, responses=WebhookEventSerializer)
    @action(detail=True, methods=["post"])
    def mark_processed(self, request, pk=None):
        from django.utils import timezone

        event = self.get_object()
        event.is_processed = True
        event.processed_at = timezone.now()
        event.save(update_fields=["is_processed", "processed_at", "updated_at"])
        return Response(WebhookEventSerializer(event).data)
