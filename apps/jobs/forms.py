"""Form for creating/editing scheduled jobs."""
from django import forms

from apps.jobs.models import ScheduledJob


class ScheduledJobForm(forms.ModelForm):
    class Meta:
        model = ScheduledJob
        fields = ["name", "job_type", "client", "endpoint", "method", "schedule", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nightly CRM sync"}),
            "job_type": forms.Select(attrs={"class": "form-select"}),
            "client": forms.Select(attrs={"class": "form-select"}),
            "endpoint": forms.TextInput(attrs={"class": "form-control", "placeholder": "/health"}),
            "method": forms.Select(attrs={"class": "form-select"}),
            "schedule": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def save(self, commit=True):
        job = super().save(commit=False)
        # Seed next_run so scheduled jobs are immediately "due-aware".
        if job.schedule != "manual" and job.next_run is None:
            job.next_run = job.compute_next_run()
        if commit:
            job.save()
        return job
