"""Dashboard overview (stats, trend chart, activity feed) + templates gallery."""
import json
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDate
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone

from apps.core.integration_templates import INTEGRATION_TEMPLATES, get_template
from apps.dispatcher.models import DispatchEvent, DispatchStatus
from apps.integrations.models import ApiClient, RequestLog
from apps.jobs.models import JobStatus, ScheduledJob
from apps.webhooks.models import WebhookEvent

TREND_DAYS = 14


def _health_status(recent_logs_qs) -> dict:
    """Derive an at-a-glance integration health label from recent requests."""
    window = recent_logs_qs.filter(created_at__gte=timezone.now() - timedelta(hours=24))
    total = window.count()
    if total == 0:
        return {"label": "No traffic", "state": "muted", "rate": None}
    success = window.filter(is_success=True).count()
    rate = round((success / total) * 100, 1)
    if rate >= 95:
        state, label = "success", "Healthy"
    elif rate >= 75:
        state, label = "warning", "Degraded"
    else:
        state, label = "danger", "Unhealthy"
    return {"label": label, "state": state, "rate": rate}


def _trend_series():
    """Success/failure counts per day for the last ``TREND_DAYS`` days."""
    start = (timezone.now() - timedelta(days=TREND_DAYS - 1)).date()
    rows = (
        RequestLog.objects.filter(created_at__date__gte=start)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(
            success=Count("id", filter=Q(is_success=True)),
            failure=Count("id", filter=Q(is_success=False)),
        )
    )
    by_day = {r["day"]: r for r in rows}

    labels, success, failure = [], [], []
    for offset in range(TREND_DAYS):
        day = start + timedelta(days=offset)
        labels.append(day.strftime("%b %d"))
        row = by_day.get(day)
        success.append(row["success"] if row else 0)
        failure.append(row["failure"] if row else 0)
    return {"labels": labels, "success": success, "failure": failure}


def _activity_feed():
    """Unified, most-recent-first timeline across the toolkit's subsystems."""
    items = []

    for log in RequestLog.objects.select_related("client")[:8]:
        items.append({
            "kind": "request", "icon": "activity",
            "title": f"{log.method} {log.endpoint or log.url}",
            "subtitle": (log.client.name if log.client else "Ad-hoc") +
                        f" · {log.status_code or 'ERR'} · {log.response_time_ms} ms",
            "state": "success" if log.is_success else "danger",
            "timestamp": log.created_at, "url": log.get_absolute_url(),
        })
    for ev in WebhookEvent.objects.select_related("provider")[:6]:
        items.append({
            "kind": "webhook", "icon": "webhook",
            "title": f"Webhook · {ev.event_type or 'event'}",
            "subtitle": f"{ev.provider_slug or 'unknown'} · {ev.get_verification_result_display()}",
            "state": "success" if ev.signature_valid else "warning",
            "timestamp": ev.created_at, "url": ev.get_absolute_url(),
        })
    for ev in DispatchEvent.objects.all()[:6]:
        items.append({
            "kind": "dispatch", "icon": "shuffle",
            "title": f"Dispatch · {ev.event_type or ev.idempotency_key}",
            "subtitle": f"{ev.source_system} · {ev.get_status_display()}",
            "state": {"completed": "success", "failed": "danger", "processing": "info"}.get(ev.status, "warning"),
            "timestamp": ev.created_at, "url": ev.get_absolute_url(),
        })
    for job in ScheduledJob.objects.filter(last_run__isnull=False)[:5]:
        items.append({
            "kind": "job", "icon": "clock",
            "title": f"Job · {job.name}",
            "subtitle": f"{job.get_schedule_display()} · {job.last_result or job.get_last_status_display()}",
            "state": "success" if job.last_status == JobStatus.SUCCESS else "danger",
            "timestamp": job.last_run, "url": job.get_absolute_url(),
        })

    items.sort(key=lambda i: i["timestamp"], reverse=True)
    return items[:12]


@login_required
def dashboard_home(request):
    logs = RequestLog.objects.all()
    total_requests = logs.count()
    successful = logs.filter(is_success=True).count()
    failed = total_requests - successful
    avg_ms = logs.aggregate(v=Avg("response_time_ms"))["v"] or 0

    pending_jobs = (
        DispatchEvent.objects.filter(status=DispatchStatus.PENDING).count()
        + ScheduledJob.objects.filter(is_active=True, last_status=JobStatus.NEVER).count()
    )

    cards = [
        {"label": "API Clients", "value": ApiClient.objects.count(), "icon": "server", "accent": "cyan",
         "hint": f"{ApiClient.objects.filter(is_active=True).count()} active"},
        {"label": "Total Requests", "value": total_requests, "icon": "activity", "accent": "violet",
         "hint": "all time"},
        {"label": "Successful", "value": successful, "icon": "check-circle", "accent": "green",
         "hint": f"{round((successful / total_requests * 100) if total_requests else 0, 1)}% success"},
        {"label": "Failed", "value": failed, "icon": "x-circle", "accent": "red",
         "hint": "needs attention" if failed else "all clear"},
        {"label": "Avg Response", "value": f"{int(avg_ms)} ms", "icon": "gauge", "accent": "amber",
         "hint": "mean latency"},
        {"label": "Pending Jobs", "value": pending_jobs, "icon": "hourglass", "accent": "blue",
         "hint": "awaiting processing"},
        {"label": "Webhook Events", "value": WebhookEvent.objects.count(), "icon": "webhook", "accent": "pink",
         "hint": f"{WebhookEvent.objects.filter(signature_valid=True).count()} verified"},
        {"label": "Dispatch Events", "value": DispatchEvent.objects.count(), "icon": "shuffle", "accent": "teal",
         "hint": f"{DispatchEvent.objects.filter(status=DispatchStatus.COMPLETED).count()} completed"},
    ]

    context = {
        "cards": cards,
        "health": _health_status(logs),
        "trend_json": json.dumps(_trend_series()),
        "activity": _activity_feed(),
        "top_clients": ApiClient.objects.all()[:5],
        "recent_failures": logs.filter(is_success=False)[:5],
    }
    return render(request, "dashboard/home.html", context)


@login_required
def gallery(request):
    return render(request, "gallery/list.html", {"templates": INTEGRATION_TEMPLATES})


@login_required
def gallery_detail(request, slug):
    template = get_template(slug)
    if template is None:
        raise Http404("Unknown integration template.")
    context = {
        "template": template,
        "sample_request_json": json.dumps(template["sample_request"], indent=2),
        "sample_webhook_json": json.dumps(template["sample_webhook"], indent=2),
        "retry_json": json.dumps(template["recommended_retry"], indent=2),
    }
    return render(request, "gallery/detail.html", context)
