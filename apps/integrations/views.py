"""Server-rendered screens: API client CRUD, request runner, request logs."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.dateparse import parse_date
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.integrations.forms import ApiClientForm, RequestRunnerForm
from apps.integrations.models import ApiClient, HttpMethod, RequestLog
from apps.integrations.services import execute_and_log


# ── API Client CRUD ─────────────────────────────────────────────────────────
class ClientListView(LoginRequiredMixin, ListView):
    model = ApiClient
    template_name = "integrations/client_list.html"
    context_object_name = "clients"
    paginate_by = 12

    def get_queryset(self):
        qs = ApiClient.objects.all().order_by("name")
        if search := self.request.GET.get("q", "").strip():
            qs = qs.filter(Q(name__icontains=search) | Q(base_url__icontains=search))
        return qs


class ClientDetailView(LoginRequiredMixin, DetailView):
    model = ApiClient
    template_name = "integrations/client_detail.html"
    context_object_name = "client"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["recent_logs"] = self.object.request_logs.all()[:10]
        return ctx


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = ApiClient
    form_class = ApiClientForm
    template_name = "integrations/client_form.html"

    def form_valid(self, form):
        messages.success(self.request, f"API client “{form.instance.name}” created.")
        return super().form_valid(form)


class ClientUpdateView(LoginRequiredMixin, UpdateView):
    model = ApiClient
    form_class = ApiClientForm
    template_name = "integrations/client_form.html"

    def form_valid(self, form):
        messages.success(self.request, f"API client “{form.instance.name}” updated.")
        return super().form_valid(form)


class ClientDeleteView(LoginRequiredMixin, DeleteView):
    model = ApiClient
    template_name = "integrations/client_confirm_delete.html"
    success_url = reverse_lazy("integrations:client_list")

    def form_valid(self, form):
        messages.success(self.request, f"API client “{self.object.name}” deleted.")
        return super().form_valid(form)


# ── Request Runner ──────────────────────────────────────────────────────────
@login_required
def request_runner(request):
    form = RequestRunnerForm(request.POST or None)
    result = None
    log = None

    if request.method == "POST" and form.is_valid():
        client = form.cleaned_data["client"]
        try:
            log, http_result = execute_and_log(
                client,
                form.cleaned_data["method"],
                form.cleaned_data.get("endpoint") or "",
                params=form.cleaned_data.get("query_params") or None,
                json_body=form.cleaned_data.get("body"),
                headers=form.cleaned_data.get("headers") or None,
            )
            result = http_result
            if http_result.ok:
                messages.success(request, f"{http_result.status_code} · {http_result.elapsed_ms} ms")
            else:
                messages.warning(
                    request,
                    f"Request failed: {http_result.error or 'unknown error'} "
                    f"(after {http_result.attempts} attempt(s)).",
                )
        except Exception as exc:  # pragma: no cover - defensive UI guard
            messages.error(request, f"Could not run request: {exc}")

    context = {
        "form": form,
        "result": result,
        "log": log,
        "recent_logs": RequestLog.objects.select_related("client")[:8],
    }
    return render(request, "integrations/runner.html", context)


# ── Request Logs ────────────────────────────────────────────────────────────
@login_required
def log_list(request):
    logs = RequestLog.objects.select_related("client").all()

    # Filters
    client_id = request.GET.get("client")
    method = request.GET.get("method")
    status = request.GET.get("status")  # success | failure
    status_code = request.GET.get("status_code")
    date_from = request.GET.get("from")
    date_to = request.GET.get("to")
    search = request.GET.get("q", "").strip()

    if client_id:
        logs = logs.filter(client_id=client_id)
    if method:
        logs = logs.filter(method=method.upper())
    if status == "success":
        logs = logs.filter(is_success=True)
    elif status == "failure":
        logs = logs.filter(is_success=False)
    if status_code:
        logs = logs.filter(status_code=status_code)
    if date_from and (parsed := parse_date(date_from)):
        logs = logs.filter(created_at__date__gte=parsed)
    if date_to and (parsed := parse_date(date_to)):
        logs = logs.filter(created_at__date__lte=parsed)
    if search:
        logs = logs.filter(Q(url__icontains=search) | Q(endpoint__icontains=search) | Q(error_message__icontains=search))

    paginator = Paginator(logs, 20)
    page = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page,
        "logs": page.object_list,
        "clients": ApiClient.objects.all().order_by("name"),
        "methods": HttpMethod.choices,
        "filters": {
            "client": client_id or "",
            "method": method or "",
            "status": status or "",
            "status_code": status_code or "",
            "from": date_from or "",
            "to": date_to or "",
            "q": search,
        },
        "total_count": paginator.count,
    }
    return render(request, "integrations/log_list.html", context)


@login_required
def log_detail(request, pk):
    log = get_object_or_404(RequestLog.objects.select_related("client"), pk=pk)
    return render(request, "integrations/log_detail.html", {"log": log})
