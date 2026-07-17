"""
`python manage.py seed_demo`

Populates the toolkit with a realistic demo dataset so the dashboard, charts,
and every list view look alive out of the box. Safe to re-run — it clears the
demo rows it manages first (never touches your superuser account).
"""
import json
import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.core.services import compute_signature
from apps.dispatcher.models import DispatchEvent, DispatchStatus
from apps.integrations.models import ApiClient, RequestLog
from apps.jobs.models import JobStatus, ScheduledJob
from apps.webhooks.models import VerificationResult, WebhookEvent, WebhookProvider

User = get_user_model()

DEMO_ADMIN = {"username": "admin", "password": "admin123", "email": "admin@toolkit.local"}


class Command(BaseCommand):
    help = "Seed the database with demo data (clients, logs, webhooks, dispatch, jobs)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing toolkit data first.")

    def handle(self, *args, **options):
        random.seed(42)  # deterministic demo data
        if options["reset"]:
            self._reset()

        admin = self._ensure_admin()
        clients = self._seed_clients()
        self._seed_request_logs(clients)
        providers = self._seed_webhook_providers()
        self._seed_webhook_events(providers)
        self._seed_dispatch_events()
        self._seed_jobs(clients)

        self.stdout.write(self.style.SUCCESS("\n✔ Demo data seeded successfully."))
        self.stdout.write(
            "  " + " · ".join(
                [
                    f"{ApiClient.objects.count()} clients",
                    f"{RequestLog.objects.count()} request logs",
                    f"{WebhookProvider.objects.count()} webhook providers",
                    f"{WebhookEvent.objects.count()} webhook events",
                    f"{DispatchEvent.objects.count()} dispatch events",
                    f"{ScheduledJob.objects.count()} scheduled jobs",
                ]
            )
        )
        self.stdout.write(self.style.WARNING(f"\n  Admin login → {admin.username} / {DEMO_ADMIN['password']}\n"))

    # ── helpers ──────────────────────────────────────────────────────────────
    def _reset(self):
        RequestLog.objects.all().delete()
        WebhookEvent.objects.all().delete()
        DispatchEvent.objects.all().delete()
        ScheduledJob.objects.all().delete()
        ApiClient.objects.all().delete()
        WebhookProvider.objects.all().delete()
        self.stdout.write(self.style.NOTICE("  Reset: cleared existing toolkit data."))

    def _ensure_admin(self):
        admin, created = User.objects.get_or_create(
            username=DEMO_ADMIN["username"],
            defaults={"email": DEMO_ADMIN["email"], "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password(DEMO_ADMIN["password"])
            admin.save()
            self.stdout.write(self.style.SUCCESS(f"  Created admin user '{admin.username}'."))
        return admin

    def _seed_clients(self):
        specs = [
            {
                "name": "Stripe Payments (live)", "base_url": "https://api.stripe.com",
                "auth_type": "bearer", "auth_key": "sk_live_demo_51H8xExampleKey",
                "timeout": 20, "retry_count": 4, "backoff_strategy": "exponential", "backoff_factor": 0.5,
                "headers": {"Accept": "application/json"},
                "notes": "Primary payment processor. Retries on 429/5xx with exponential backoff.",
            },
            {
                "name": "HubSpot CRM", "base_url": "https://api.hubapi.com",
                "auth_type": "api_key", "auth_key": "pat-na1-demo-key", "auth_key_name": "Authorization",
                "timeout": 30, "retry_count": 3, "backoff_strategy": "exponential", "backoff_factor": 1.0,
                "headers": {"Content-Type": "application/json"},
                "notes": "Two-way contact + deal sync.",
            },
            {
                "name": "Internal Warehouse API", "base_url": "https://warehouse.internal.acme.io",
                "auth_type": "basic", "auth_username": "svc_toolkit", "auth_password": "demo-secret",
                "timeout": 25, "retry_count": 5, "backoff_strategy": "linear", "backoff_factor": 1.0,
                "notes": "Inventory levels + fulfilment. Linear backoff to be gentle on the ERP.",
            },
        ]
        clients = []
        for spec in specs:
            client, _ = ApiClient.objects.get_or_create(name=spec["name"], defaults=spec)
            clients.append(client)
        self.stdout.write(f"  Seeded {len(clients)} API clients.")
        return clients

    def _seed_request_logs(self, clients):
        if RequestLog.objects.exists():
            return
        endpoints = {
            clients[0]: [("POST", "/v1/charges"), ("GET", "/v1/balance"), ("GET", "/v1/customers")],
            clients[1]: [("POST", "/crm/v3/objects/contacts"), ("GET", "/crm/v3/objects/deals")],
            clients[2]: [("PUT", "/inventory/set"), ("GET", "/inventory/levels")],
        }
        now = timezone.now()
        created = []
        for i in range(10):
            client = clients[i % len(clients)]
            method, path = random.choice(endpoints[client])
            success = random.random() > 0.28
            status_code = random.choice([200, 200, 201, 200]) if success else random.choice([429, 500, 503, 401])
            log = RequestLog.objects.create(
                client=client, method=method, url=f"{client.base_url}{path}", endpoint=path,
                query_params={"limit": 20} if method == "GET" else {},
                request_headers={"Accept": "application/json"},
                request_payload=json.dumps({"amount": 4999, "currency": "usd"}) if method == "POST" else "",
                status_code=status_code,
                response_headers={"Content-Type": "application/json"},
                response_body=json.dumps({"ok": success, "id": f"obj_{1000 + i}"}),
                response_time_ms=random.randint(80, 1400),
                attempts=1 if success else random.randint(2, 4),
                is_success=success,
                error_message="" if success else f"HTTP {status_code} after retries",
            )
            created.append(log.pk)
            # Backdate across the trend window so the chart shows movement.
            backdated = now - timedelta(days=random.randint(0, 12), hours=random.randint(0, 23))
            RequestLog.objects.filter(pk=log.pk).update(created_at=backdated)
        self.stdout.write(f"  Seeded {len(created)} request logs.")

    def _seed_webhook_providers(self):
        specs = [
            {"name": "Stripe Webhooks", "secret_key": "whsec_demo_stripe_secret",
             "signature_header": "Stripe-Signature", "algorithm": "sha256"},
            {"name": "GitHub Webhooks", "secret_key": "ghs_demo_github_secret",
             "signature_header": "X-Hub-Signature-256", "algorithm": "sha256"},
            {"name": "Shopify Webhooks", "secret_key": "shpss_demo_shopify_secret",
             "signature_header": "X-Shopify-Hmac-Sha256", "algorithm": "sha256"},
        ]
        providers = []
        for spec in specs:
            provider, _ = WebhookProvider.objects.get_or_create(name=spec["name"], defaults=spec)
            providers.append(provider)
        self.stdout.write(f"  Seeded {len(providers)} webhook providers.")
        return providers

    def _seed_webhook_events(self, providers):
        if WebhookEvent.objects.exists():
            return
        event_types = ["charge.succeeded", "invoice.paid", "push", "issues.opened",
                       "orders/create", "products/update", "refund.created", "checkout.completed"]
        now = timezone.now()
        for i in range(8):
            provider = providers[i % len(providers)]
            payload = json.dumps({"type": event_types[i], "id": f"evt_{2000 + i}", "data": {"n": i}})
            valid = random.random() > 0.3
            if valid:
                _ = compute_signature(provider.secret_key, payload, provider.algorithm)
                result = VerificationResult.VALID
            else:
                result = random.choice([VerificationResult.INVALID, VerificationResult.MISSING])
            event = WebhookEvent.objects.create(
                provider=provider, provider_slug=provider.slug, event_type=event_types[i],
                raw_payload=payload, headers={provider.signature_header: "sha256=demo", "Content-Type": "application/json"},
                remote_addr=f"203.0.113.{10 + i}",
                signature_valid=valid, verification_result=result,
                is_processed=valid and random.random() > 0.4,
            )
            backdated = now - timedelta(days=random.randint(0, 10), hours=random.randint(0, 23))
            WebhookEvent.objects.filter(pk=event.pk).update(created_at=backdated)
        self.stdout.write("  Seeded 8 webhook events.")

    def _seed_dispatch_events(self):
        if DispatchEvent.objects.exists():
            return
        specs = [
            ("order-1042-paid", "payments", "charge.succeeded", DispatchStatus.COMPLETED, 1),
            ("crm-contact-512001", "crm", "contact.created", DispatchStatus.COMPLETED, 1),
            ("inv-sync-808950810", "warehouse", "inventory.updated", DispatchStatus.PENDING, 0),
            ("email-welcome-7781", "email", "message.queued", DispatchStatus.FAILED, 3),
            ("sms-otp-4821", "sms", "message.sent", DispatchStatus.PROCESSING, 1),
        ]
        now = timezone.now()
        for i, (key, source, etype, status, attempts) in enumerate(specs):
            ev = DispatchEvent.objects.create(
                idempotency_key=key, source_system=source, event_type=etype,
                payload={"ref": key, "index": i}, status=status, attempt_count=attempts,
                last_error="Downstream 503 — will retry" if status == DispatchStatus.FAILED else "",
                processed_at=now if status == DispatchStatus.COMPLETED else None,
            )
            backdated = now - timedelta(days=random.randint(0, 6), hours=random.randint(0, 20))
            DispatchEvent.objects.filter(pk=ev.pk).update(created_at=backdated)
        self.stdout.write("  Seeded 5 dispatch events.")

    def _seed_jobs(self, clients):
        specs = [
            {"name": "Nightly CRM Contact Sync", "job_type": "sync", "client": clients[1],
             "endpoint": "/crm/v3/objects/contacts", "method": "GET", "schedule": "daily",
             "last_status": JobStatus.SUCCESS, "last_result": "200 in 342 ms"},
            {"name": "Hourly Inventory Pull", "job_type": "sync", "client": clients[2],
             "endpoint": "/inventory/levels", "method": "GET", "schedule": "hourly",
             "last_status": JobStatus.SUCCESS, "last_result": "200 in 128 ms"},
            {"name": "Stripe Balance Health Check", "job_type": "health_check", "client": clients[0],
             "endpoint": "/v1/balance", "method": "GET", "schedule": "manual",
             "last_status": JobStatus.NEVER, "last_result": ""},
        ]
        now = timezone.now()
        for spec in specs:
            job, created = ScheduledJob.objects.get_or_create(name=spec["name"], defaults=spec)
            if created and job.schedule != "manual":
                job.last_run = now - timedelta(hours=random.randint(1, 10))
                job.next_run = job.compute_next_run(from_time=job.last_run)
                job.save(update_fields=["last_run", "next_run"])
        self.stdout.write("  Seeded 3 scheduled jobs.")
