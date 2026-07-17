# Testing

The toolkit ships with **40 tests** covering the business-critical logic. They never touch the network — a scripted fake HTTP session (`apps/core/testing.py`) drives the retry engine deterministically.

## Run

```bash
# Docker (bypasses the entrypoint; test runner builds its own DB)
docker compose run --rm --entrypoint sh web -c "python manage.py test"

# Local virtualenv
python manage.py test

# Verbose / a single app
python manage.py test --verbosity=2
python manage.py test apps.core
```

Expected output ends with:

```
Ran 40 tests in ~0.0s
OK
```

## Coverage by requirement

| Requirement | Where | What's asserted |
|-------------|-------|-----------------|
| **API client model** | `apps/integrations/tests.py` | defaults, `__str__`, `success_rate` math, empty-state |
| **Request logging** | `apps/integrations/tests.py` | `execute_and_log` persists a matching log on success **and** failure (status, attempts, payload, error) |
| **Retry service** | `apps/core/tests.py` | success path, retry-then-succeed on 5xx, give-up after budget, **no retry on 4xx**, timeout & connection-error capture, non-JSON body safety, backoff math for all three strategies, auth header/tuple construction |
| **Webhook signature verification** | `apps/core/tests.py`, `apps/webhooks/tests.py` | HMAC roundtrip, `sha256=` prefix, wrong secret, tampered body, empty signature; service marks valid/invalid/missing/inactive/unknown; case-insensitive header lookup; receive endpoint returns **200 vs 401** |
| **Idempotency duplicate prevention** | `apps/dispatcher/tests.py` | first call processes; **duplicate key is not processed twice**; handler failure recorded; reprocess bumps attempts; handler receives the event |
| **Scheduled job manual trigger** | `apps/jobs/tests.py` | success updates bookkeeping + logs the run; failure sets FAILED; missing client fails gracefully; manual schedule leaves `next_run` empty |

## Test design highlights

- **No sleeping:** the retry client accepts an injectable `sleep_func`, so backoff logic is verified instantly.
- **No network:** `FakeSession` returns scripted `FakeResponse`s or raises scripted exceptions (timeouts, connection errors).
- **Real DB paths:** model/service/endpoint tests use Django's `TestCase` against a transactional test database.

## Manual end-to-end checks

With the app running (`docker compose up -d`), you can reproduce the automated functional checks:

```bash
# Idempotent dispatch — first is created, second is a skipped duplicate
curl -u admin:admin123 -X POST http://localhost:<APP_PORT>/api/v1/dispatch-events/dispatch/ \
  -H "Content-Type: application/json" -d '{"idempotency_key":"demo-1","source_system":"cli"}'
# → 201 {"duplicate": false, ...}
curl -u admin:admin123 -X POST http://localhost:<APP_PORT>/api/v1/dispatch-events/dispatch/ \
  -H "Content-Type: application/json" -d '{"idempotency_key":"demo-1","source_system":"cli"}'
# → 200 {"duplicate": true, ...}
```
