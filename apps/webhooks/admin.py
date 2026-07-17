from django.contrib import admin

from apps.webhooks.models import WebhookEvent, WebhookProvider


@admin.register(WebhookProvider)
class WebhookProviderAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "signature_header", "algorithm", "is_active", "event_count")
    list_filter = ("algorithm", "is_active")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ("id", "provider_slug", "event_type", "verification_result", "signature_valid", "is_processed", "created_at")
    list_filter = ("verification_result", "signature_valid", "is_processed")
    search_fields = ("provider_slug", "event_type")
    date_hierarchy = "created_at"
