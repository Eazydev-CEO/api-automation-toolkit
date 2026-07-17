"""Dispatcher URLs (mounted under /dispatch/)."""
from django.urls import path

from apps.dispatcher import views

app_name = "dispatcher"

urlpatterns = [
    path("", views.dispatch_list, name="list"),
    path("new/", views.dispatch_create, name="create"),
    path("<int:pk>/", views.dispatch_detail, name="detail"),
    path("<int:pk>/reprocess/", views.dispatch_reprocess, name="reprocess"),
]
