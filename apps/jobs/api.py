"""DRF viewset for scheduled jobs, including a manual run action."""
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.jobs.models import ScheduledJob
from apps.jobs.serializers import ScheduledJobSerializer
from apps.jobs.services import run_job


@extend_schema(tags=["Scheduled Jobs"])
class ScheduledJobViewSet(viewsets.ModelViewSet):
    queryset = ScheduledJob.objects.select_related("client").all()
    serializer_class = ScheduledJobSerializer
    search_fields = ["name", "endpoint"]
    ordering_fields = ["name", "last_run", "created_at"]

    @extend_schema(tags=["Scheduled Jobs"], request=None, responses=ScheduledJobSerializer)
    @action(detail=True, methods=["post"])
    def run(self, request, pk=None):
        """Trigger this job immediately and return its updated record."""
        job = self.get_object()
        result = run_job(job)
        data = ScheduledJobSerializer(result.job).data
        data["run_ok"] = result.ok
        data["run_message"] = result.message
        return Response(data)
