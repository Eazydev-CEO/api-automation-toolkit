# Changelog

All notable changes to the API Automation Toolkit are documented here. Format loosely follows [Keep a Changelog](https://keepachangelog.com/); versioning is [SemVer](https://semver.org/).

## [1.0.0] — 2026-07-08

Initial release.

### Added
- **Dashboard** with overview cards (clients, requests, success/failure, avg response time, pending jobs, webhook events, dispatch events), integration health status, a 14-day success/failure trend chart (Chart.js, vendored), and a unified recent-activity timeline. Centered max-width (1600px) layout.
- **API Client Manager** — CRUD for reusable HTTP clients (None/API Key/Bearer/Basic auth, headers, timeout, retry count, backoff strategy/factor, active flag, notes).
- **Request Runner** — send ad-hoc requests through a client's retry policy and inspect status/headers/JSON/timing; every run logged.
- **Request Logging** — immutable audit trail with filters (client, method, status, success/failure, date range, search) and pagination.
- **Retry + Backoff Engine** — reusable, framework-agnostic `RetryHttpClient` with exponential/linear/fixed backoff, transient-only retries, structured `HttpResult`, and injectable sleep for deterministic tests.
- **Webhook Verification** — providers with HMAC secrets and a CSRF-exempt, signature-verifying receive endpoint (200 valid / 401 invalid); all deliveries persisted; events dashboard with processed toggle.
- **Idempotent Dispatch Layer** — `DispatchEvent` keyed by a unique idempotency key; duplicates recognized and skipped; reprocess support.
- **Scheduled Jobs** — manual trigger now plus a `run_due_jobs` command for cron/Celery; per-job run bookkeeping.
- **Integration Templates** gallery — payment webhook, CRM sync, inventory sync, email, SMS/WhatsApp blueprints.
- **REST API** for all resources with **drf-spectacular** OpenAPI docs (Swagger UI + ReDoc); secrets are write-only.
- **Authentication** — Django login protects all dashboard pages.
- **`seed_demo`** management command — 3 clients, 10 logs, 3 providers, 8 events, 5 dispatch events, 3 jobs, plus an `admin/admin123` account.
- **Docker** — Dockerfile, Compose, entrypoint, and a dynamic free-port picker (`scripts/pick_port.py`, range 40000–49999) that never disturbs existing processes.
- **40 tests** across the retry engine, logging, signatures, idempotency and job triggers.
- **Premium dark UI** — glassmorphism cards, sidebar, sticky topbar, toasts, badges, empty/loading states, responsive to 320px.
- Documentation: README, FEATURES, SETUP, DOCKER, TESTING, API, CHANGELOG.

[1.0.0]: #
