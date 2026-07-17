"""Tests for the scheduled job manual trigger."""
from unittest import mock

from django.test import TestCase

from apps.core.services import RetryHttpClient
from apps.core.testing import FakeResponse, FakeSession
from apps.integrations.models import ApiClient, RequestLog
from apps.jobs.models import JobStatus, ScheduledJob
from apps.jobs.services import run_job


class RunJobTests(TestCase):
    def setUp(self):
        self.api = ApiClient.objects.create(name="Job API", base_url="https://api.test", retry_count=1)
        self.job = ScheduledJob.objects.create(
            name="Health Check", client=self.api, endpoint="/health", method="GET", schedule="hourly"
        )

    def _patched_client(self, outcomes):
        return RetryHttpClient(
            base_url=self.api.base_url, session=FakeSession(outcomes),
            sleep_func=lambda s: None, retry_count=1, backoff_factor=0.01,
        )

    def test_manual_trigger_success_updates_bookkeeping(self):
        with mock.patch(
            "apps.integrations.services.build_client_from_model",
            return_value=self._patched_client([FakeResponse(200, {"ok": True})]),
        ):
            result = run_job(self.job)

        self.job.refresh_from_db()
        self.assertTrue(result.ok)
        self.assertEqual(self.job.last_status, JobStatus.SUCCESS)
        self.assertIsNotNone(self.job.last_run)
        self.assertIsNotNone(self.job.next_run)          # hourly → next_run scheduled
        self.assertEqual(RequestLog.objects.count(), 1)  # the run is logged

    def test_manual_trigger_failure_sets_failed_status(self):
        with mock.patch(
            "apps.integrations.services.build_client_from_model",
            return_value=self._patched_client([FakeResponse(500)]),
        ):
            result = run_job(self.job)

        self.job.refresh_from_db()
        self.assertFalse(result.ok)
        self.assertEqual(self.job.last_status, JobStatus.FAILED)

    def test_job_without_client_fails_gracefully(self):
        job = ScheduledJob.objects.create(name="Orphan", endpoint="/x", schedule="manual")
        result = run_job(job)
        self.assertFalse(result.ok)
        self.assertEqual(job.last_status, JobStatus.FAILED)
        self.assertIn("No API client", job.last_result)

    def test_next_run_none_for_manual_schedule(self):
        job = ScheduledJob.objects.create(name="Manual", client=self.api, endpoint="/x", schedule="manual")
        with mock.patch(
            "apps.integrations.services.build_client_from_model",
            return_value=self._patched_client([FakeResponse(200, {})]),
        ):
            run_job(job)
        job.refresh_from_db()
        self.assertIsNone(job.next_run)
