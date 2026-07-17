# Features

A deep dive into each subsystem of the API Automation Toolkit.

## 1. Dashboard (`/`)
A dark, glassmorphism operations overview with a centered **max-width (1600px)** layout so it never stretches on ultrawide/curved monitors.

- **Overview cards:** Total API clients, Total requests, Successful, Failed, Avg response time, Pending jobs, Webhook events, Dispatch events.
- **Integration health status:** derived from the last 24h of requests → *Healthy* (≥95%), *Degraded* (≥75%), *Unhealthy*, or *No traffic*.
- **Trend chart:** 14-day success vs. failure line chart (Chart.js, vendored locally so it works offline).
- **Activity timeline:** a unified, most-recent-first feed across requests, webhooks, dispatch events and job runs.

## 2. API Client Manager (`/clients/`)
Full CRUD for reusable, typed HTTP clients.

| Field | Notes |
|-------|-------|
| Name, Base URL | Identity |
| Auth type | None · API Key · Bearer Token · Basic Auth |
| Auth key / header name / username / password | Shown conditionally by auth type |
| Headers (JSON) | Merged into every request |
| Timeout, Retry count | Transport policy |
| Backoff strategy + factor | Fixed / Linear / Exponential |
| Active, Notes | Status & docs |

Secrets are **write-only** in the REST API and never rendered back.

## 3. Request Runner (`/runner/`)
Pick a client, choose a method (GET/POST/PUT/PATCH/DELETE), set an endpoint, query params, headers and JSON body, then **Send**. The response panel shows status code, timing, attempt count, response headers and a formatted JSON body (copy-to-clipboard). Every run is persisted as a request log.

## 4. Request Logging (`/logs/`)
An immutable audit trail. Each log stores client, method, URL, endpoint, request headers/payload, status code, response headers, body preview, response time, attempts, success flag and error message.

**Filters:** client · method · success/failure · status code · date range · full-text search.

## 5. Retry + Backoff Engine
`apps/core/services/http_client.py` — the reusable heart of the toolkit, deliberately free of Django/view coupling.

- Retries only **transient** failures: connection errors, timeouts, and retryable status codes (`408, 425, 429, 500, 502, 503, 504`). 4xx client errors fail fast.
- Backoff strategies: **exponential** (`factor·2ⁿ`), **linear** (`factor·(n+1)`), **fixed** (`factor`), capped by `TOOLKIT_MAX_BACKOFF_SECONDS`.
- Always returns a structured `HttpResult` (`ok`, `status_code`, `headers`, `body`, `json`, `elapsed_ms`, `attempts`, `error`, `error_type`) — callers never handle raw exceptions.
- The sleep function is injectable, so retry logic is unit-tested deterministically with **zero** real waiting.

```python
from apps.core.services import RetryHttpClient
client = RetryHttpClient(base_url="https://api.example.com", retry_count=4, backoff_strategy="exponential")
result = client.get("/health")
print(result.ok, result.status_code, result.elapsed_ms, result.attempts)
```

## 6. Webhook Verification (`/webhooks/`)
- **Providers** hold a name, HMAC secret, signature header name, hash algorithm (sha256 default), active flag — each with its own auto-generated receive URL.
- **Receive endpoint** `POST /webhooks/receive/<slug>/` (CSRF-exempt; authenticity is proven by the signature, not a cookie): verifies the HMAC against the raw body, **persists every delivery** (even forgeries, for audit), and returns **200** (valid) or **401** (invalid/missing/inactive/unknown).
- **Events dashboard** lists deliveries with verification result and processed state; each event can be toggled processed/unprocessed.
- Constant-time comparison (`hmac.compare_digest`) and tolerant of `sha256=<hex>` prefixes.

## 7. Idempotent Dispatch Layer (`/dispatch/`)
Process events **exactly once**, keyed by an idempotency key.

- Enforced at two levels: a DB `unique` constraint on `idempotency_key` (race-safe insert-or-fetch) **and** a status guard so completed/in-flight events are never re-run.
- Statuses: `pending → processing → completed | failed`, with attempt count, last error and processed timestamp.
- Try it from the UI: dispatch a key, then dispatch the **same** key again — the second call is skipped as a duplicate.

## 8. Scheduled Jobs (`/jobs/`)
Recurring outbound calls against an API client.

- Fields: name, job type, client, endpoint, method, schedule (manual/hourly/daily), active, last run/next run, last status/result.
- **Manual trigger** from the dashboard now; the identical `run_job` service powers `python manage.py run_due_jobs`, ready to wire into cron / Celery beat / a Kubernetes CronJob.

## 9. Integration Templates (`/gallery/`)
Copy-ready starter blueprints for **Payment webhook**, **CRM sync**, **Inventory sync**, **Email service** and **SMS/WhatsApp** integrations. Each shows required auth fields, a sample request, a sample webhook payload and recommended retry settings.

## 10. REST API + Swagger (`/api/`)
DRF endpoints for clients, request logs, webhook providers, webhook events, dispatch events and scheduled jobs — plus custom actions (dispatch, run job, mark processed). Documented via drf-spectacular: **Swagger UI** at `/api/docs/`, **ReDoc** at `/api/redoc/`, raw schema at `/api/schema/`. See [API.md](API.md).

## 11. Authentication
Django's session auth guards every dashboard page (`LoginRequiredMixin` / `login_required`). The REST API uses session + basic auth with `IsAuthenticatedOrReadOnly`.

## 12. Design
Premium dark theme, glassmorphism cards, fixed sidebar, sticky topbar, toast messages, status badges, empty & loading states, responsive down to 320px, and a strict centered max-width layout on every dashboard page.
