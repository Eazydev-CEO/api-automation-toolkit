from django.contrib import admin

from apps.jobs.models import ScheduledJob


@admin.register(ScheduledJob)
class ScheduledJobAdmin(admin.ModelAdmin):
    list_display = ("name", "job_type", "client", "method", "schedule", "is_active", "last_status", "last_run")
    list_filter = ("job_type", "schedule", "is_active", "last_status")
    search_fields = ("name", "endpoint")
