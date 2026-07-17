"""Custom template filters/tags for formatting JSON, status badges, etc."""
import json

from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter(name="pretty_json")
def pretty_json(value):
    """Pretty-print a dict/list/JSON string with 2-space indentation."""
    if value in (None, ""):
        return ""
    try:
        if isinstance(value, (dict, list)):
            return json.dumps(value, indent=2, ensure_ascii=False)
        return json.dumps(json.loads(value), indent=2, ensure_ascii=False)
    except (ValueError, TypeError):
        return str(value)


@register.filter(name="status_badge")
def status_badge(code):
    """Map an HTTP status code (or None) to a semantic badge class."""
    try:
        code = int(code)
    except (TypeError, ValueError):
        return "muted"
    if 200 <= code < 300:
        return "success"
    if 300 <= code < 400:
        return "info"
    if 400 <= code < 500:
        return "warning"
    return "danger"


@register.filter(name="state_badge")
def state_badge(state):
    """Map a workflow state string to a badge class."""
    mapping = {
        "completed": "success",
        "processed": "success",
        "success": "success",
        "active": "success",
        "pending": "warning",
        "processing": "info",
        "manual": "muted",
        "failed": "danger",
        "error": "danger",
        "inactive": "muted",
        "invalid": "danger",
        "valid": "success",
    }
    return mapping.get(str(state).lower(), "muted")


@register.filter(name="get_item")
def get_item(dictionary, key):
    """Dictionary lookup by variable key inside templates."""
    if hasattr(dictionary, "get"):
        return dictionary.get(key)
    return None


@register.simple_tag
def query_transform(request, **kwargs):
    """Return the current query string with ``kwargs`` overridden (for paging/filters)."""
    updated = request.GET.copy()
    for key, value in kwargs.items():
        if value is None or value == "":
            updated.pop(key, None)
        else:
            updated[key] = value
    encoded = updated.urlencode()
    return mark_safe(f"?{encoded}" if encoded else "")
