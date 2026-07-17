"""Tests for the idempotent dispatch layer."""
from django.test import TestCase

from apps.dispatcher.models import DispatchEvent, DispatchStatus
from apps.dispatcher.services import dispatch, reprocess_event


class IdempotentDispatchTests(TestCase):
    def test_first_dispatch_creates_and_processes(self):
        outcome = dispatch("key-1", "payments", event_type="charge.succeeded", payload={"a": 1})
        self.assertTrue(outcome.created)
        self.assertTrue(outcome.processed)
        self.assertFalse(outcome.duplicate)
        self.assertEqual(outcome.event.status, DispatchStatus.COMPLETED)
        self.assertEqual(outcome.event.attempt_count, 1)
        self.assertEqual(DispatchEvent.objects.count(), 1)

    def test_duplicate_key_is_not_processed_twice(self):
        dispatch("key-dup", "payments")
        outcome = dispatch("key-dup", "payments")

        self.assertTrue(outcome.duplicate)
        self.assertFalse(outcome.processed)
        # Still exactly one row, and it was only processed once.
        self.assertEqual(DispatchEvent.objects.count(), 1)
        self.assertEqual(DispatchEvent.objects.get(idempotency_key="key-dup").attempt_count, 1)

    def test_handler_failure_marks_failed_and_records_error(self):
        def boom(event):
            raise RuntimeError("downstream 503")

        outcome = dispatch("key-fail", "email", handler=boom)
        self.assertEqual(outcome.event.status, DispatchStatus.FAILED)
        self.assertIn("downstream 503", outcome.event.last_error)

    def test_reprocess_runs_handler_again(self):
        def boom(event):
            raise RuntimeError("temporary")

        outcome = dispatch("key-retry", "email", handler=boom)
        self.assertEqual(outcome.event.status, DispatchStatus.FAILED)

        # A subsequent healthy reprocess completes it and bumps the attempt count.
        result = reprocess_event(outcome.event, handler=lambda e: None)
        self.assertEqual(result.event.status, DispatchStatus.COMPLETED)
        self.assertEqual(result.event.attempt_count, 2)

    def test_handler_receives_the_event(self):
        seen = {}

        def handler(event):
            seen["key"] = event.idempotency_key
            seen["payload"] = event.payload

        dispatch("key-ctx", "crm", payload={"contact": 512}, handler=handler)
        self.assertEqual(seen["key"], "key-ctx")
        self.assertEqual(seen["payload"], {"contact": 512})
