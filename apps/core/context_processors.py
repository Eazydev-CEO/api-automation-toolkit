"""Template context available on every page (branding + sidebar counts)."""
from django.urls import reverse


def toolkit_context(request):
    """Inject lightweight, cache-cheap globals for the base template."""
    nav = [
        {"label": "Dashboard", "url_name": "dashboard:home", "icon": "grid", "match": "/"},
        {"label": "API Clients", "url_name": "integrations:client_list", "icon": "server", "match": "/clients/"},
        {"label": "Request Runner", "url_name": "integrations:runner", "icon": "play", "match": "/runner/"},
        {"label": "Request Logs", "url_name": "integrations:log_list", "icon": "list", "match": "/logs/"},
        {"label": "Webhooks", "url_name": "webhooks:event_list", "icon": "webhook", "match": "/webhooks/"},
        {"label": "Dispatch Layer", "url_name": "dispatcher:list", "icon": "shuffle", "match": "/dispatch/"},
        {"label": "Scheduled Jobs", "url_name": "jobs:list", "icon": "clock", "match": "/jobs/"},
        {"label": "Integration Templates", "url_name": "dashboard:gallery", "icon": "layers", "match": "/gallery/"},
    ]

    items = []
    for entry in nav:
        try:
            url = reverse(entry["url_name"])
        except Exception:
            url = "#"
        active = False
        path = request.path
        if entry["match"] == "/":
            active = path == "/"
        else:
            active = path.startswith(entry["match"])
        items.append({**entry, "resolved_url": url, "active": active})

    return {
        "TOOLKIT_NAME": "API Automation Toolkit",
        "TOOLKIT_TAGLINE": "Typed clients · retries · webhooks · idempotent dispatch",
        "nav_items": items,
        "api_docs_url": "/api/docs/",
    }
