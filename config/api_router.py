"""
Single DRF router aggregating every app's API viewsets under /api/v1/.
"""
from rest_framework.routers import DefaultRouter

from apps.dispatcher.api import DispatchEventViewSet
from apps.integrations.api import ApiClientViewSet, RequestLogViewSet
from apps.jobs.api import ScheduledJobViewSet
from apps.webhooks.api import WebhookEventViewSet, WebhookProviderViewSet

router = DefaultRouter()
router.register("clients", ApiClientViewSet, basename="apiclient")
router.register("request-logs", RequestLogViewSet, basename="requestlog")
router.register("webhook-providers", WebhookProviderViewSet, basename="webhookprovider")
router.register("webhook-events", WebhookEventViewSet, basename="webhookevent")
router.register("dispatch-events", DispatchEventViewSet, basename="dispatchevent")
router.register("scheduled-jobs", ScheduledJobViewSet, basename="scheduledjob")

urlpatterns = router.urls
