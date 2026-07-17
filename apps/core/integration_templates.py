"""
Prebuilt integration starter templates (feature #9).

Each template is a self-contained blueprint a developer can copy when a fresh
integration lands: the auth fields it needs, a sample request, a sample webhook
payload, and recommended retry settings. Kept as plain data so it can be served
to the gallery UI *and* returned from the API without a database round-trip.
"""

INTEGRATION_TEMPLATES = [
    {
        "slug": "payment-webhook",
        "name": "Payment Webhook Integration",
        "category": "Payments",
        "icon": "credit-card",
        "accent": "#22d3ee",
        "summary": "Receive and verify signed payment events (charge succeeded, refund, chargeback).",
        "auth_fields": [
            {"name": "secret_key", "label": "Webhook Signing Secret", "type": "secret"},
            {"name": "api_key", "label": "Secret API Key (sk_live_…)", "type": "secret"},
        ],
        "sample_request": {
            "method": "POST",
            "path": "/v1/charges",
            "headers": {"Authorization": "Bearer sk_live_xxx", "Content-Type": "application/json"},
            "body": {"amount": 4999, "currency": "usd", "source": "tok_visa", "description": "Order #1042"},
        },
        "sample_webhook": {
            "id": "evt_1P9x2a",
            "type": "charge.succeeded",
            "data": {"object": {"id": "ch_3P9x", "amount": 4999, "currency": "usd", "paid": True}},
        },
        "signature_header": "X-Signature",
        "recommended_retry": {"retry_count": 4, "backoff_strategy": "exponential", "backoff_factor": 0.5, "timeout": 20},
    },
    {
        "slug": "crm-sync",
        "name": "CRM Sync Integration",
        "category": "CRM",
        "icon": "users",
        "accent": "#a78bfa",
        "summary": "Two-way contact/lead sync with a CRM (HubSpot, Salesforce, Pipedrive).",
        "auth_fields": [
            {"name": "api_key", "label": "Private App Token", "type": "secret"},
        ],
        "sample_request": {
            "method": "POST",
            "path": "/crm/v3/objects/contacts",
            "headers": {"Authorization": "Bearer pat-xxx", "Content-Type": "application/json"},
            "body": {"properties": {"email": "jane@acme.io", "firstname": "Jane", "lifecyclestage": "lead"}},
        },
        "sample_webhook": {
            "subscriptionType": "contact.propertyChange",
            "objectId": 512001,
            "propertyName": "lifecyclestage",
            "propertyValue": "customer",
        },
        "signature_header": "X-HubSpot-Signature-v3",
        "recommended_retry": {"retry_count": 3, "backoff_strategy": "exponential", "backoff_factor": 1.0, "timeout": 30},
    },
    {
        "slug": "inventory-sync",
        "name": "Stock / Inventory Sync",
        "category": "Commerce",
        "icon": "package",
        "accent": "#34d399",
        "summary": "Keep stock levels aligned between a store and a warehouse/ERP system.",
        "auth_fields": [
            {"name": "api_key", "label": "Store API Key", "type": "secret"},
            {"name": "api_secret", "label": "Store API Secret", "type": "secret"},
        ],
        "sample_request": {
            "method": "PUT",
            "path": "/admin/api/2024-01/inventory_levels/set.json",
            "headers": {"X-Api-Key": "xxx", "Content-Type": "application/json"},
            "body": {"location_id": 655441, "inventory_item_id": 808950810, "available": 37},
        },
        "sample_webhook": {
            "inventory_item_id": 808950810,
            "location_id": 655441,
            "available": 37,
            "updated_at": "2026-07-08T10:15:00Z",
        },
        "signature_header": "X-Shop-Hmac-Sha256",
        "recommended_retry": {"retry_count": 5, "backoff_strategy": "linear", "backoff_factor": 1.0, "timeout": 25},
    },
    {
        "slug": "email-service",
        "name": "Email Service Integration",
        "category": "Messaging",
        "icon": "mail",
        "accent": "#f472b6",
        "summary": "Send transactional email and track delivery/bounce/open events.",
        "auth_fields": [
            {"name": "api_key", "label": "Email API Key", "type": "secret"},
        ],
        "sample_request": {
            "method": "POST",
            "path": "/v3/mail/send",
            "headers": {"Authorization": "Bearer SG.xxx", "Content-Type": "application/json"},
            "body": {
                "personalizations": [{"to": [{"email": "user@acme.io"}]}],
                "from": {"email": "noreply@yourapp.io"},
                "subject": "Welcome aboard",
                "content": [{"type": "text/plain", "value": "Thanks for signing up!"}],
            },
        },
        "sample_webhook": {"email": "user@acme.io", "event": "delivered", "timestamp": 1752000000, "sg_message_id": "abc"},
        "signature_header": "X-Twilio-Email-Event-Webhook-Signature",
        "recommended_retry": {"retry_count": 3, "backoff_strategy": "exponential", "backoff_factor": 0.5, "timeout": 15},
    },
    {
        "slug": "sms-whatsapp",
        "name": "SMS / WhatsApp Provider",
        "category": "Messaging",
        "icon": "message-circle",
        "accent": "#fbbf24",
        "summary": "Send SMS/WhatsApp messages and receive delivery + inbound-reply webhooks.",
        "auth_fields": [
            {"name": "account_sid", "label": "Account SID", "type": "text"},
            {"name": "auth_token", "label": "Auth Token", "type": "secret"},
        ],
        "sample_request": {
            "method": "POST",
            "path": "/2010-04-01/Accounts/AC_xxx/Messages.json",
            "headers": {"Content-Type": "application/x-www-form-urlencoded"},
            "body": {"To": "whatsapp:+15551234567", "From": "whatsapp:+15550000000", "Body": "Your OTP is 4821"},
        },
        "sample_webhook": {
            "MessageSid": "SM123",
            "MessageStatus": "delivered",
            "To": "whatsapp:+15551234567",
            "From": "whatsapp:+15550000000",
        },
        "signature_header": "X-Twilio-Signature",
        "recommended_retry": {"retry_count": 4, "backoff_strategy": "exponential", "backoff_factor": 0.75, "timeout": 20},
    },
]


def get_template(slug: str):
    """Return a single template blueprint by slug, or ``None``."""
    return next((t for t in INTEGRATION_TEMPLATES if t["slug"] == slug), None)
