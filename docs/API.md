# REST API

Base path: **`/api/v1/`** · Interactive docs: **`/api/docs/`** (Swagger) · **`/api/redoc/`** · Schema: **`/api/schema/`**

**Auth:** Session (when browsing logged-in) or HTTP Basic. Permission is `IsAuthenticatedOrReadOnly` — reads are open, writes require auth. Secrets (API keys, signing secrets, passwords) are **write-only** and never returned.

## Endpoints

| Resource | Endpoint | Methods |
|----------|----------|---------|
| API Clients | `/api/v1/clients/` | GET, POST |
| API Client | `/api/v1/clients/{id}/` | GET, PUT, PATCH, DELETE |
| Client logs | `/api/v1/clients/{id}/logs/` | GET |
| Request Logs | `/api/v1/request-logs/` | GET (read-only) |
| Webhook Providers | `/api/v1/webhook-providers/` | GET, POST, PUT, PATCH, DELETE |
| Webhook Events | `/api/v1/webhook-events/` | GET (read-only) |
| Webhook Event mark processed | `/api/v1/webhook-events/{id}/mark_processed/` | POST |
| Dispatch Events | `/api/v1/dispatch-events/` | GET (read-only) |
| **Idempotent dispatch** | `/api/v1/dispatch-events/dispatch/` | POST |
| Scheduled Jobs | `/api/v1/scheduled-jobs/` | GET, POST, PUT, PATCH, DELETE |
| Run job now | `/api/v1/scheduled-jobs/{id}/run/` | POST |

Common query params: `?search=` (where supported), `?ordering=`, `?page=`; plus resource filters like `request-logs?client=1&method=GET&success=true&status_code=200` and `webhook-events?provider=1&result=valid&valid=true`.

## Examples

### Create an API client
```bash
curl -u admin:admin123 -X POST http://localhost:<APP_PORT>/api/v1/clients/ \
  -H "Content-Type: application/json" \
  -d '{
        "name": "Example API",
        "base_url": "https://api.example.com",
        "auth_type": "bearer",
        "auth_key": "tok_secret",
        "timeout": 20,
        "retry_count": 4,
        "backoff_strategy": "exponential",
        "backoff_factor": 0.5
      }'
```

### Idempotent dispatch (the same key twice)
```bash
# First → 201 Created, "duplicate": false
curl -u admin:admin123 -X POST http://localhost:<APP_PORT>/api/v1/dispatch-events/dispatch/ \
  -H "Content-Type: application/json" \
  -d '{"idempotency_key":"order-1042-paid","source_system":"payments","event_type":"charge.succeeded","payload":{"amount":4999}}'

# Second → 200 OK, "duplicate": true  (NOT reprocessed)
curl -u admin:admin123 -X POST http://localhost:<APP_PORT>/api/v1/dispatch-events/dispatch/ \
  -H "Content-Type: application/json" \
  -d '{"idempotency_key":"order-1042-paid","source_system":"payments"}'
```

### Run a scheduled job now
```bash
curl -u admin:admin123 -X POST http://localhost:<APP_PORT>/api/v1/scheduled-jobs/3/run/
# → job record with run_ok + run_message
```

### List failed request logs
```bash
curl -u admin:admin123 "http://localhost:<APP_PORT>/api/v1/request-logs/?success=false&method=POST"
```

## Webhook receive (public, signature-verified)

Not part of `/api/v1/` — providers POST directly to their receive URL:

```bash
POST /webhooks/receive/<provider-slug>/
Header: <signature-header>: <hmac-hex>     # e.g. Stripe-Signature: 3a7b...
Body:   <raw json>                         # signed with the provider's secret
```

Returns **200** `{"accepted": true, ...}` for a valid signature, **401** `{"accepted": false, ...}` otherwise. Every delivery is stored as a `WebhookEvent`.
