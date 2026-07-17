"""Tests for API client models and request logging."""
from unittest import mock

from django.test import TestCase

from apps.core.services import RetryHttpClient
from apps.core.testing import FakeResponse, FakeSession
from apps.integrations.models import ApiClient, RequestLog
from apps.integrations.services import execute_and_log


class ApiClientModelTests(TestCase):
    def test_str_and_defaults(self):
        client = ApiClient.objects.create(name="Test API", base_url="https://api.test")
        self.assertEqual(str(client), "Test API")
        self.assertEqual(client.auth_type, "none")
        self.assertEqual(client.retry_count, 3)
        self.assertTrue(client.is_active)

    def test_success_rate_computes_from_logs(self):
        client = ApiClient.objects.create(name="Rates", base_url="https://api.test")
        RequestLog.objects.create(client=client, method="GET", url="https://api.test/a", is_success=True)
        RequestLog.objects.create(client=client, method="GET", url="https://api.test/b", is_success=True)
        RequestLog.objects.create(client=client, method="GET", url="https://api.test/c", is_success=False)

        self.assertEqual(client.total_requests, 3)
        self.assertEqual(client.success_count, 2)
        self.assertEqual(client.failure_count, 1)
        self.assertAlmostEqual(client.success_rate, 66.7, places=1)

    def test_success_rate_zero_when_no_logs(self):
        client = ApiClient.objects.create(name="Empty", base_url="https://api.test")
        self.assertEqual(client.success_rate, 0.0)


class RequestLogTests(TestCase):
    def test_status_class_mapping(self):
        client = ApiClient.objects.create(name="C", base_url="https://api.test")
        ok = RequestLog.objects.create(client=client, method="GET", url="u", status_code=200, is_success=True)
        client_err = RequestLog.objects.create(client=client, method="GET", url="u", status_code=404)
        server_err = RequestLog.objects.create(client=client, method="GET", url="u", status_code=500)
        network = RequestLog.objects.create(client=client, method="GET", url="u", status_code=None)

        self.assertEqual(ok.status_class, "success")
        self.assertEqual(client_err.status_class, "warning")
        self.assertEqual(server_err.status_class, "danger")
        self.assertEqual(network.status_class, "danger")


class ExecuteAndLogTests(TestCase):
    """The service must run the request AND persist a matching RequestLog."""

    def setUp(self):
        self.client_model = ApiClient.objects.create(
            name="Loggable", base_url="https://api.test", retry_count=2, backoff_factor=0.01
        )

    def _patched_client(self, outcomes):
        session = FakeSession(outcomes)
        return RetryHttpClient(base_url=self.client_model.base_url, session=session, sleep_func=lambda s: None,
                               retry_count=self.client_model.retry_count, backoff_factor=0.01)

    def test_successful_call_creates_success_log(self):
        with mock.patch(
            "apps.integrations.services.build_client_from_model",
            return_value=self._patched_client([FakeResponse(200, {"ok": True})]),
        ):
            log, result = execute_and_log(self.client_model, "GET", "/health")

        self.assertTrue(result.ok)
        self.assertEqual(RequestLog.objects.count(), 1)
        self.assertTrue(log.is_success)
        self.assertEqual(log.status_code, 200)
        self.assertEqual(log.method, "GET")
        self.assertEqual(log.endpoint, "/health")

    def test_failed_call_records_error_and_attempts(self):
        with mock.patch(
            "apps.integrations.services.build_client_from_model",
            return_value=self._patched_client([FakeResponse(500)]),
        ):
            log, result = execute_and_log(self.client_model, "POST", "/charge", json_body={"amount": 10})

        self.assertFalse(result.ok)
        self.assertFalse(log.is_success)
        self.assertEqual(log.status_code, 500)
        self.assertEqual(log.attempts, 3)               # 1 + 2 retries
        self.assertNotEqual(log.error_message, "")
        self.assertIn("amount", log.request_payload)
