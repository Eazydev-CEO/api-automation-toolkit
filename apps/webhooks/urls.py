"""Webhook URLs (mounted under /webhooks/)."""
from django.urls import path

from apps.webhooks import views

app_name = "webhooks"

urlpatterns = [
    # Events dashboard is the landing page for this section.
    path("", views.event_list, name="event_list"),
    path("events/<int:pk>/", views.event_detail, name="event_detail"),
    path("events/<int:pk>/toggle-processed/", views.event_mark_processed, name="event_toggle"),
    # Providers
    path("providers/", views.ProviderListView.as_view(), name="provider_list"),
    path("providers/new/", views.ProviderCreateView.as_view(), name="provider_create"),
    path("providers/<int:pk>/", views.ProviderDetailView.as_view(), name="provider_detail"),
    path("providers/<int:pk>/edit/", views.ProviderUpdateView.as_view(), name="provider_update"),
    path("providers/<int:pk>/delete/", views.ProviderDeleteView.as_view(), name="provider_delete"),
    # Public receive endpoint (signature-verified, CSRF-exempt).
    path("receive/<slug:slug>/", views.receive_webhook, name="receive"),
]
