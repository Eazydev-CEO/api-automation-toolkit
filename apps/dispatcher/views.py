"""Screens for the idempotent dispatch layer."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.dispatcher.forms import DispatchForm
from apps.dispatcher.models import DispatchEvent, DispatchStatus
from apps.dispatcher.services import dispatch, reprocess_event


@login_required
def dispatch_list(request):
    events = DispatchEvent.objects.all()
    status = request.GET.get("status")
    source = request.GET.get("source")
    if status:
        events = events.filter(status=status)
    if source:
        events = events.filter(source_system__icontains=source)

    form = DispatchForm()
    paginator = Paginator(events, 20)
    page = paginator.get_page(request.GET.get("page"))

    context = {
        "form": form,
        "page_obj": page,
        "events": page.object_list,
        "statuses": DispatchStatus.choices,
        "filters": {"status": status or "", "source": source or ""},
        "total_count": paginator.count,
        "stats": {
            "pending": DispatchEvent.objects.filter(status=DispatchStatus.PENDING).count(),
            "completed": DispatchEvent.objects.filter(status=DispatchStatus.COMPLETED).count(),
            "failed": DispatchEvent.objects.filter(status=DispatchStatus.FAILED).count(),
        },
    }
    return render(request, "dispatcher/list.html", context)


@login_required
@require_POST
def dispatch_create(request):
    form = DispatchForm(request.POST)
    if form.is_valid():
        outcome = dispatch(
            form.cleaned_data["idempotency_key"],
            form.cleaned_data["source_system"],
            event_type=form.cleaned_data.get("event_type", ""),
            payload=form.cleaned_data.get("payload") or {},
        )
        if outcome.duplicate:
            messages.warning(
                request,
                f"Duplicate idempotency key “{outcome.event.idempotency_key}” — "
                f"skipped (already {outcome.event.status}). This is the guarantee working.",
            )
        else:
            messages.success(
                request,
                f"Event dispatched · key “{outcome.event.idempotency_key}” · {outcome.summary}.",
            )
    else:
        for field, errors in form.errors.items():
            for err in errors:
                messages.error(request, f"{field}: {err}")
    return redirect("dispatcher:list")


@login_required
def dispatch_detail(request, pk):
    event = get_object_or_404(DispatchEvent, pk=pk)
    return render(request, "dispatcher/detail.html", {"event": event})


@login_required
@require_POST
def dispatch_reprocess(request, pk):
    event = get_object_or_404(DispatchEvent, pk=pk)
    outcome = reprocess_event(event)
    messages.success(request, f"Re-processed event #{event.pk} · now {outcome.event.status}.")
    return redirect("dispatcher:detail", pk=event.pk)
