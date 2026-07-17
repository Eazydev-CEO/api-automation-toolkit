from django.contrib import admin

from apps.integrations.models import ApiClient, RequestLog


@admin.register(ApiClient)
class ApiClientAdmin(admin.ModelAdmin):
    list_display = ("name", "base_url", "auth_type", "is_active", "retry_count", "created_at")
    list_filter = ("auth_type", "is_active", "backoff_strategy")
    search_fields = ("name", "base_url", "notes")


@admin.register(RequestLog)
class RequestLogAdmin(admin.ModelAdmin):
    list_display = ("method", "url", "status_code", "is_success", "response_time_ms", "created_at")
    list_filter = ("method", "is_success", "status_code")
    search_fields = ("url", "endpoint", "error_message")
    date_hierarchy = "created_at"
