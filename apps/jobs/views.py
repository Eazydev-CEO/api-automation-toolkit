"""Scheduled job screens + manual trigger."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, UpdateView

from apps.jobs.forms import ScheduledJobForm
from apps.jobs.models import JobStatus, ScheduledJob
from apps.jobs.services import run_job


@login_required
def job_list(request):
    jobs = ScheduledJob.objects.select_related("client").all()
    context = {
        "jobs": jobs,
        "stats": {
            "total": jobs.count(),
            "active": jobs.filter(is_active=True).count(),
            "failing": jobs.filter(last_status=JobStatus.FAILED).count(),
        },
    }
    return render(request, "jobs/list.html", context)


class JobDetailView(LoginRequiredMixin, DetailView):
    model = ScheduledJob
    template_name = "jobs/detail.html"
    context_object_name = "job"


class JobCreateView(LoginRequiredMixin, CreateView):
    model = ScheduledJob
    form_class = ScheduledJobForm
    template_name = "jobs/form.html"

    def form_valid(self, form):
        messages.success(self.request, f"Job “{form.instance.name}” created.")
        return super().form_valid(form)


class JobUpdateView(LoginRequiredMixin, UpdateView):
    model = ScheduledJob
    form_class = ScheduledJobForm
    template_name = "jobs/form.html"

    def form_valid(self, form):
        messages.success(self.request, f"Job “{form.instance.name}” updated.")
        return super().form_valid(form)


class JobDeleteView(LoginRequiredMixin, DeleteView):
    model = ScheduledJob
    template_name = "jobs/confirm_delete.html"
    success_url = reverse_lazy("jobs:list")

    def form_valid(self, form):
        messages.success(self.request, f"Job “{self.object.name}” deleted.")
        return super().form_valid(form)


@login_required
@require_POST
def job_run(request, pk):
    job = get_object_or_404(ScheduledJob, pk=pk)
    result = run_job(job)
    if result.ok:
        messages.success(request, f"“{job.name}” ran successfully · {result.message}")
    else:
        messages.warning(request, f"“{job.name}” failed · {result.message}")
    next_url = request.POST.get("next") or "jobs:list"
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect(next_url)
