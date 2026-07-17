<div align="center">

# API Automation Toolkit

**Reusable Django/DRF building blocks for testing APIs, automating backend workflows, and integrating third-party systems — with a production-grade operations dashboard.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.15-A30000)](https://www.django-rest-framework.org/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Tests](https://img.shields.io/badge/tests-40%20passing-34d399)](docs/TESTING.md)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

</div>

---

## Overview

Every API integration re-implements the same plumbing: authentication, retries, backoff, timeouts, validation, error handling, request logging, webhook signature verification, scheduled jobs, and idempotency. That work gets rewritten — slightly differently, and slightly more buggily — on every project.

**API Automation Toolkit** centralizes those patterns into tested, reusable components behind a clean operations dashboard, so a new integration becomes configuration rather than boilerplate.

## The problem it solves

| Recurring pain | How the toolkit solves it |
|---|---|
| Retry/backoff logic copy-pasted and subtly wrong | One tested `RetryHttpClient` — retries only *transient* failures, fails fast on 4xx, never raises |
| "Did that API call actually go out?" | Every outbound request is logged with payload, status, timing, attempts and errors |
| Unverified webhooks accepting forged payloads | HMAC signature verification with constant-time comparison; forgeries rejected **and** recorded for audit |
| Duplicate events processed twice (double charges, double emails) | Idempotent dispatch layer keyed by a unique idempotency key |
| Integration config scattered across settings and scripts | Typed, reusable API clients with auth + retry policy in one place |
| Scheduled syncs bolted on with ad-hoc cron scripts | Scheduled jobs with manual triggers today and a cron/Celery-ready runner |

## Key features

- **📊 Operations dashboard** — overview cards (clients, requests, success/failure, average response time, pending jobs, webhook events, dispatch events), live integration health, a 14-day success/failure trend chart, and a unified activity timeline.
- **🧩 API client manager** — full CRUD for reusable HTTP clients: base URL, auth (None / API Key / Bearer / Basic), default headers, timeout, retry count, backoff strategy and factor.
- **▶️ Request runner** — compose and send a request through a client's retry policy; inspect status, headers, formatted JSON and timing. Every run is logged.
- **🗂️ Request logging** — an immutable audit trail with filters by client, method, status, success/failure, date range and free-text search.
- **🔁 Retry + backoff engine** — framework-agnostic, with exponential / linear / fixed strategies, capped sleeps, and a structured `HttpResult` so callers never handle raw exceptions.
- **🔐 Webhook verification** — per-provider HMAC secrets and receive URLs; valid payloads return `200`, forgeries return `401`, and every delivery is persisted.
- **♻️ Idempotent dispatch layer** — process each event exactly once; duplicates are detected and skipped.
- **⏰ Scheduled jobs** — recurring outbound calls with manual triggers and a `run_due_jobs` command ready for cron / Celery beat.
- **📚 Integration templates** — copy-ready blueprints for payment webhooks, CRM sync, inventory sync, email and SMS/WhatsApp providers.
- **🧪 REST API + OpenAPI** — DRF endpoints for every resource with Swagger UI and ReDoc. Secrets are write-only and never returned.
- **🔒 Authentication** — Django auth protects every dashboard page.

## Screenshots

> The interface ships with a **dark theme by design** — it is currently the only theme available, so no light-theme capture is included.

### Dashboard — dark theme

![Dashboard overview — dark theme](docs/screenshots/dashboard.png)

### API client manager

![API client manager](docs/screenshots/clients.png)

### Request runner

![Request runner](docs/screenshots/runner.png)

### Request logs

![Request logs with filters](docs/screenshots/logs.png)

### Webhook events

![Webhook events](docs/screenshots/webhooks.png)

### Scheduled jobs

![Scheduled jobs](docs/screenshots/jobs.png)

<details>
<summary><strong>More screens</strong> — idempotent dispatch &amp; integration templates</summary>

### Idempotent dispatch layer

![Idempotent dispatch layer](docs/screenshots/dispatch.png)

### Integration templates

![Integration templates gallery](docs/screenshots/gallery.png)

</details>

## Tech stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.12 · Django 5.1 · Django REST Framework 3.15 · drf-spectacular (OpenAPI) · Requests |
| **Frontend** | Django templates · custom CSS (glassmorphism, responsive, max-width layout) · vanilla JS · Chart.js (vendored, works offline) |
| **Database** | SQLite (zero-config local development) |
| **Serving** | Gunicorn · WhiteNoise |
| **Ops** | Docker · Docker Compose · dynamic free-port selection |
| **Quality** | Django test framework — 40 tests, no network required |

## Docker setup

> Requires Docker Desktop. No local Python needed.

```bash
git clone https://github.com/Eazydev-CEO/api-automation-toolkit.git
cd api-automation-toolkit

# 1) Pick a guaranteed-free host port (40000–49999) and write it to .env
python scripts/pick_port.py

# 2) Build and run
docker compose up -d --build

# 3) Open the printed URL, e.g. http://localhost:49862
```

On first boot the container automatically applies migrations, collects static files, and seeds demo data (including the demo admin account).

**No local Python?** Copy the environment template and run:

```bash
cp .env.example .env        # ships with a default APP_PORT
docker compose up -d --build
```

If that port is busy, set `APP_PORT` in `.env` to any free port in `40000–49999`.

Useful commands:

```bash
docker compose logs -f      # follow logs
docker compose ps           # status and published port
docker compose down         # stop (data persists in ./data)
```

## Local setup

Requires Python 3.11 or 3.12.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env

python manage.py migrate
python manage.py seed_demo
python manage.py runserver         # http://127.0.0.1:8000
```

### Sign in

| Username | Password |
|---|---|
| `admin` | `admin123` |

This is a **local demo account** created by the seed command. Create your own instead with:

```bash
python manage.py createsuperuser
# Docker: docker compose exec web python manage.py createsuperuser
```

## Environment variables

Configuration is environment-driven with safe defaults — the project boots with zero configuration. Copy `.env.example` to `.env` to customize. **No real secrets are committed to this repository.**

| Variable | Default | Description |
|---|---|---|
| `APP_PORT` | `48080` | Host port Docker publishes (the container always listens on 8000) |
| `DJANGO_DEBUG` | `True` | Debug mode. Set `False` for any shared deployment |
| `DJANGO_SECRET_KEY` | dev placeholder | **Set a long random value for any real deployment** |
| `DJANGO_ALLOWED_HOSTS` | `*` | Comma-separated allowed hosts |
| `DJANGO_TIME_ZONE` | `UTC` | Server timezone |
| `SEED_DEMO` | `1` | Seed demo data on container boot (`0` to disable) |
| `TOOLKIT_MAX_BACKOFF_SECONDS` | `8` | Ceiling for a single retry backoff sleep |
| `DJANGO_SUPERUSER_USERNAME` / `_PASSWORD` / `_EMAIL` | — | If set, a superuser is created on boot |

## Demo data

```bash
python manage.py seed_demo             # idempotent
python manage.py seed_demo --reset     # wipe toolkit data first

# Docker:
docker compose exec web python manage.py seed_demo
```

Seeds **3 API clients · 10 request logs · 3 webhook providers · 8 webhook events · 5 dispatch events · 3 scheduled jobs**, plus the demo admin account.

## Tests

```bash
python manage.py test

# Docker:
docker compose run --rm --entrypoint sh web -c "python manage.py test"
```

**40 tests**, covering the retry/backoff engine, request logging, webhook signature verification, idempotency duplicate-prevention and the scheduled-job trigger. The suite never touches the network — a scripted fake HTTP session drives the retry engine deterministically, so it runs in well under a second.

See [docs/TESTING.md](docs/TESTING.md) for the full coverage matrix.

## API documentation

Interactive OpenAPI documentation ships with the app:

| Resource | URL |
|---|---|
| **Swagger UI** | `/api/docs/` |
| **ReDoc** | `/api/redoc/` |
| **OpenAPI schema** | `/api/schema/` |

| Endpoint | Methods |
|---|---|
| `/api/v1/clients/` | GET, POST, PUT, PATCH, DELETE |
| `/api/v1/clients/{id}/logs/` | GET |
| `/api/v1/request-logs/` | GET |
| `/api/v1/webhook-providers/` | GET, POST, PUT, PATCH, DELETE |
| `/api/v1/webhook-events/` | GET |
| `/api/v1/webhook-events/{id}/mark_processed/` | POST |
| `/api/v1/dispatch-events/` | GET |
| `/api/v1/dispatch-events/dispatch/` | POST — **idempotent** |
| `/api/v1/scheduled-jobs/` | GET, POST, PUT, PATCH, DELETE |
| `/api/v1/scheduled-jobs/{id}/run/` | POST |

Idempotency in one example — the same key twice:

```bash
# First call  -> 201 Created, "duplicate": false
curl -u admin:admin123 -X POST http://localhost:<APP_PORT>/api/v1/dispatch-events/dispatch/ \
  -H "Content-Type: application/json" \
  -d '{"idempotency_key":"order-1042-paid","source_system":"payments"}'

# Second call -> 200 OK, "duplicate": true  (NOT reprocessed)
curl -u admin:admin123 -X POST http://localhost:<APP_PORT>/api/v1/dispatch-events/dispatch/ \
  -H "Content-Type: application/json" \
  -d '{"idempotency_key":"order-1042-paid","source_system":"payments"}'
```

Full reference: [docs/API.md](docs/API.md).

## Folder structure

```
api_automation_toolkit/
├── config/                     # settings, URLs, WSGI/ASGI, DRF router
│   ├── settings.py
│   ├── urls.py
│   └── api_router.py
├── apps/
│   ├── core/                   # reusable services + demo seeding
│   │   ├── services/
│   │   │   ├── http_client.py  # retry + backoff engine
│   │   │   └── signatures.py   # HMAC webhook verification
│   │   ├── integration_templates.py
│   │   └── management/commands/seed_demo.py
│   ├── dashboard/              # overview stats, trend chart, activity feed, gallery
│   ├── integrations/           # ApiClient + RequestLog, runner, logs, REST API
│   ├── webhooks/               # providers, events, signature-verifying endpoint
│   ├── dispatcher/             # idempotent DispatchEvent + service
│   └── jobs/                   # ScheduledJob + runner + run_due_jobs command
├── templates/                  # base shell + per-feature pages
├── static/                     # css / js / vendored Chart.js
├── scripts/pick_port.py        # dynamic free-port selection
├── docs/                       # FEATURES, SETUP, DOCKER, TESTING, API, CHANGELOG
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
└── requirements.txt
```

## Documentation

| Document | Contents |
|---|---|
| [FEATURES.md](docs/FEATURES.md) | Every feature in depth |
| [SETUP.md](docs/SETUP.md) | Local and Docker setup |
| [DOCKER.md](docs/DOCKER.md) | Container design and port strategy |
| [TESTING.md](docs/TESTING.md) | How to run tests and what's covered |
| [API.md](docs/API.md) | REST endpoints and examples |
| [CHANGELOG.md](docs/CHANGELOG.md) | Version history |

## Roadmap

- [ ] **Light theme** — a full light/dark toggle (the UI is dark-only today)
- [ ] **PostgreSQL support** — swap SQLite for Postgres via `DATABASE_URL`
- [ ] **Celery + Redis** — move scheduled jobs onto a real broker (`run_due_jobs` is already the drop-in entrypoint)
- [ ] **Automatic webhook replay** — re-deliver failed events with backoff
- [ ] **Dead-letter queue** — quarantine dispatch events that exhaust their retries
- [ ] **Per-client rate limiting** — token-bucket throttling in the HTTP engine
- [ ] **Secret encryption at rest** — encrypt stored API keys and signing secrets
- [ ] **CI pipeline** — GitHub Actions running tests and linting on every push
- [ ] **Async client** — optional `httpx`/asyncio transport for high-fan-out integrations
- [ ] **Prometheus metrics** — export request/latency/error counters

## Built for real projects

This toolkit is designed to be dropped into client work, not just demoed:

- **Reusable by construction** — the retry engine, signature verification and dispatch layer are plain Python services with no view or framework coupling, so they work from views, management commands, Celery tasks or scripts.
- **Safe by default** — secrets are write-only in the API, webhook signatures use constant-time comparison, and retries never hammer a struggling upstream (capped backoff, transient-only).
- **Tested where it counts** — the 40-test suite targets the logic that causes real incidents: duplicate processing, forged webhooks and runaway retries.
- **Operable** — every outbound call is logged and every inbound webhook is auditable, including the rejected ones.
- **Deployable** — one command to run, environment-driven configuration, no host dependencies beyond Docker.

## License

Released under the [MIT License](LICENSE) — free to use, modify and distribute.

## Author

<div align="center">

### EAZYDEV

**Backend & integrations engineer** — Python · Django · DRF · APIs · Automation · Docker

[![GitHub](https://img.shields.io/badge/GitHub-Eazydev--CEO-181717?logo=github&logoColor=white)](https://github.com/Eazydev-CEO)

*Available for backend, API integration and automation work.*

</div>

<div align="center">
<sub>If this project is useful to you, consider giving it a ⭐</sub>
</div>
