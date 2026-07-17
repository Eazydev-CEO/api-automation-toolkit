"""Integrations URLs: clients/, runner/, logs/ under one namespace."""
from django.urls import path

from apps.integrations import views

app_name = "integrations"

urlpatterns = [
    # API client manager
    path("clients/", views.ClientListView.as_view(), name="client_list"),
    path("clients/new/", views.ClientCreateView.as_view(), name="client_create"),
    path("clients/<int:pk>/", views.ClientDetailView.as_view(), name="client_detail"),
    path("clients/<int:pk>/edit/", views.ClientUpdateView.as_view(), name="client_update"),
    path("clients/<int:pk>/delete/", views.ClientDeleteView.as_view(), name="client_delete"),
    # Request runner
    path("runner/", views.request_runner, name="runner"),
    # Request logs
    path("logs/", views.log_list, name="log_list"),
    path("logs/<int:pk>/", views.log_detail, name="log_detail"),
]
