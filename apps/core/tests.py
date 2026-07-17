"""Tests for the reusable retry/backoff engine and signature helpers."""
from django.test import SimpleTestCase

from apps.core.services import (
    BackoffStrategy,
    RetryHttpClient,
    build_client_from_model,
    compute_signature,
    verify_signature,
)
from apps.core.testing import FakeResponse, FakeSession, connection_error, timeout_error


class _NoSleep:
    """Records backoff durations without actually sleeping."""

    def __init__(self):
        self.delays = []

    def __call__(self, seconds):
        self.delays.append(seconds)


class RetryHttpClientTests(SimpleTestCase):
    def _client(self, session, **kwargs):
        self.sleep = _NoSleep()
        return RetryHttpClient(session=session, sleep_func=self.sleep, backoff_factor=0.1, **kwargs)

    def test_successful_request_returns_structured_result(self):
        session = FakeSession([FakeResponse(200, {"ok": True})])
        client = self._client(session)
        result = client.request("GET", "https://api.test/health")

        self.assertTrue(result.ok)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json, {"ok": True})
        self.assertEqual(result.attempts, 1)
        self.assertIsNone(result.error)

    def test_retries_on_transient_5xx_then_succeeds(self):
        session = FakeSession([FakeResponse(503), FakeResponse(503), FakeResponse(200, {"ok": True})])
        client = self._client(session, retry_count=3)
        result = client.request("GET", "https://api.test/x")

        self.assertTrue(result.ok)
        self.assertEqual(result.attempts, 3)          # 2 failures + 1 success
        self.assertEqual(len(self.sleep.delays), 2)   # backed off twice

    def test_gives_up_after_retry_budget_exhausted(self):
        session = FakeSession([FakeResponse(500)])
        client = self._client(session, retry_count=2)
        result = client.request("GET", "https://api.test/x")

        self.assertFalse(result.ok)
        self.assertEqual(result.status_code, 500)
        self.assertEqual(result.attempts, 3)          # 1 + 2 retries

    def test_does_not_retry_on_4xx_client_error(self):
        session = FakeSession([FakeResponse(404)])
        client = self._client(session, retry_count=3)
        result = client.request("GET", "https://api.test/missing")

        self.assertFalse(result.ok)
        self.assertEqual(result.status_code, 404)
        self.assertEqual(result.attempts, 1)          # fail fast, no retries

    def test_retries_on_timeout_then_raises_structured_error(self):
        session = FakeSession([timeout_error(), timeout_error(), timeout_error()])
        client = self._client(session, retry_count=2)
        result = client.request("GET", "https://api.test/slow")

        self.assertFalse(result.ok)
        self.assertEqual(result.error_type, "timeout")
        self.assertEqual(result.attempts, 3)

    def test_connection_error_is_captured_not_raised(self):
        session = FakeSession([connection_error()])
        client = self._client(session, retry_count=0)
        result = client.request("GET", "https://api.test/down")

        self.assertFalse(result.ok)
        self.assertEqual(result.error_type, "connection_error")

    def test_non_json_body_does_not_crash(self):
        session = FakeSession([FakeResponse(200, text="plain text, not json")])
        client = self._client(session)
        result = client.request("GET", "https://api.test/text")

        self.assertTrue(result.ok)
        self.assertIsNone(result.json)
        self.assertEqual(result.body, "plain text, not json")

    def test_backoff_strategies_grow_correctly(self):
        client = RetryHttpClient(backoff_strategy=BackoffStrategy.EXPONENTIAL, backoff_factor=1.0)
        self.assertEqual([client.backoff_seconds(i) for i in range(3)], [1.0, 2.0, 4.0])

        client = RetryHttpClient(backoff_strategy=BackoffStrategy.LINEAR, backoff_factor=2.0)
        self.assertEqual([client.backoff_seconds(i) for i in range(3)], [2.0, 4.0, 6.0])

        client = RetryHttpClient(backoff_strategy=BackoffStrategy.FIXED, backoff_factor=1.5)
        self.assertEqual([client.backoff_seconds(i) for i in range(3)], [1.5, 1.5, 1.5])


class BuildClientFromModelTests(SimpleTestCase):
    """The duck-typed factory applies auth without importing the ORM model."""

    class FakeModel:
        def __init__(self, **kw):
            self.base_url = "https://api.test"
            self.headers = {}
            self.timeout = 10
            self.retry_count = 2
            self.backoff_strategy = "exponential"
            self.backoff_factor = 0.5
            self.auth_type = "none"
            self.auth_key = ""
            self.auth_key_name = "X-API-Key"
            self.auth_username = ""
            self.auth_password = ""
            self.__dict__.update(kw)

    def test_bearer_auth_sets_authorization_header(self):
        client = build_client_from_model(self.FakeModel(auth_type="bearer", auth_key="tok123"))
        self.assertEqual(client.default_headers["Authorization"], "Bearer tok123")

    def test_api_key_auth_uses_custom_header_name(self):
        model = self.FakeModel(auth_type="api_key", auth_key="k", auth_key_name="X-Custom-Key")
        client = build_client_from_model(model)
        self.assertEqual(client.default_headers["X-Custom-Key"], "k")

    def test_basic_auth_sets_tuple(self):
        model = self.FakeModel(auth_type="basic", auth_username="u", auth_password="p")
        client = build_client_from_model(model)
        self.assertEqual(client.auth, ("u", "p"))


class SignatureTests(SimpleTestCase):
    SECRET = "whsec_test_secret"
    BODY = b'{"event":"charge.succeeded","amount":4999}'

    def test_compute_and_verify_roundtrip(self):
        signature = compute_signature(self.SECRET, self.BODY, "sha256")
        self.assertTrue(verify_signature(self.SECRET, self.BODY, signature, "sha256"))

    def test_prefixed_signature_is_accepted(self):
        signature = compute_signature(self.SECRET, self.BODY, "sha256")
        self.assertTrue(verify_signature(self.SECRET, self.BODY, f"sha256={signature}", "sha256"))

    def test_wrong_secret_fails(self):
        signature = compute_signature("other-secret", self.BODY, "sha256")
        self.assertFalse(verify_signature(self.SECRET, self.BODY, signature, "sha256"))

    def test_tampered_body_fails(self):
        signature = compute_signature(self.SECRET, self.BODY, "sha256")
        self.assertFalse(verify_signature(self.SECRET, b'{"amount":999999}', signature, "sha256"))

    def test_empty_signature_fails(self):
        self.assertFalse(verify_signature(self.SECRET, self.BODY, "", "sha256"))
