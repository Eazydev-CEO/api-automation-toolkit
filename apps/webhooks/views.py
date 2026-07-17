"""Webhook screens + the public signature-verifying receive endpoint."""
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.services import compute_signature
from apps.webhooks.forms import WebhookProviderForm
from apps.webhooks.models import VerificationResult, WebhookEvent, WebhookProvider
from apps.webhooks.services import ingest_webhook


# ── Provider CRUD ───────────────────────────────────────────────────────────
class ProviderListView(LoginRequiredMixin, ListView):
    model = WebhookProvider
    template_name = "webhooks/provider_list.html"
    context_object_name = "providers"


class ProviderDetailView(LoginRequiredMixin, DetailView):
    model = WebhookProvider
    template_name = "webhooks/provider_detail.html"
    context_object_name = "provider"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["recent_events"] = self.object.events.all()[:10]
        # Provide a ready-to-use sample signature so a dev can curl-test quickly.
        sample_body = json.dumps({"type": "demo.event", "data": {"ok": True}})
        ctx["sample_body"] = sample_body
        ctx["sample_signature"] = compute_signature(
            self.object.secret_key, sample_body, self.object.algorithm
        )
        return ctx


class ProviderCreateView(LoginRequiredMixin, CreateView):
    model = WebhookProvider
    form_class = WebhookProviderForm
    template_name = "webhooks/provider_form.html"

    def form_valid(self, form):
        messages.success(self.request, f"Webhook provider “{form.instance.name}” created.")
        return super().form_valid(form)


class ProviderUpdateView(LoginRequiredMixin, UpdateView):
    model = WebhookProvider
    form_class = WebhookProviderForm
    template_name = "webhooks/provider_form.html"

    def form_valid(self, form):
        messages.success(self.request, f"Webhook provider “{form.instance.name}” updated.")
        return super().form_valid(form)


class ProviderDeleteView(LoginRequiredMixin, DeleteView):
    model = WebhookProvider
    template_name = "webhooks/provider_confirm_delete.html"
    success_url = reverse_lazy("webhooks:provider_list")

    def form_valid(self, form):
        messages.success(self.request, f"Webhook provider “{self.object.name}” deleted.")
        return super().form_valid(form)


# ── Events ──────────────────────────────────────────────────────────────────
@login_required
def event_list(request):
    events = WebhookEvent.objects.select_related("provider").all()

    provider_id = request.GET.get("provider")
    result = request.GET.get("result")
    processed = request.GET.get("processed")

    if provider_id:
        events = events.filter(provider_id=provider_id)
    if result:
        events = events.filter(verification_result=result)
    if processed == "yes":
        events = events.filter(is_processed=True)
    elif processed == "no":
        events = events.filter(is_processed=False)

    paginator = Paginator(events, 20)
    page = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page,
        "events": page.object_list,
        "providers": WebhookProvider.objects.all(),
        "results": VerificationResult.choices,
        "filters": {"provider": provider_id or "", "result": result or "", "processed": processed or ""},
        "total_count": paginator.count,
    }
    return render(request, "webhooks/event_list.html", context)


@login_required
def event_detail(request, pk):
    event = get_object_or_404(WebhookEvent.objects.select_related("provider"), pk=pk)
    return render(request, "webhooks/event_detail.html", {"event": event})


@login_required
@require_POST
def event_mark_processed(request, pk):
    event = get_object_or_404(WebhookEvent, pk=pk)
    event.is_processed = not event.is_processed
    event.processed_at = timezone.now() if event.is_processed else None
    event.save(update_fields=["is_processed", "processed_at", "updated_at"])
    state = "processed" if event.is_processed else "unprocessed"
    messages.success(request, f"Event #{event.pk} marked {state}.")
    return redirect("webhooks:event_detail", pk=event.pk)


# ── Public receive endpoint ─────────────────────────────────────────────────
@csrf_exempt
@require_POST
def receive_webhook(request, slug):
    """
    Public endpoint providers POST to. Verifies the HMAC signature against the
    stored secret, records the event, and returns 200 (accepted) or 401
    (rejected). CSRF is intentionally exempt — authenticity is proven by the
    signature, not a session cookie.
    """
    remote_addr = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", ""))
    event = ingest_webhook(
        slug,
        request.body,
        dict(request.headers),
        remote_addr=remote_addr.split(",")[0].strip() if remote_addr else "",
    )

    accepted = event.verification_result == VerificationResult.VALID
    status = 200 if accepted else 401
    return JsonResponse(
        {
            "accepted": accepted,
            "event_id": event.pk,
            "result": event.verification_result,
        },
        status=status,
    )
