from django.contrib import admin

from apps.dispatcher.models import DispatchEvent


@admin.register(DispatchEvent)
class DispatchEventAdmin(admin.ModelAdmin):
    list_display = ("idempotency_key", "source_system", "event_type", "status", "attempt_count", "created_at")
    list_filter = ("status", "source_system")
    search_fields = ("idempotency_key", "source_system", "event_type")
    date_hierarchy = "created_at"
