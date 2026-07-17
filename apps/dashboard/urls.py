"""Dashboard + integration templates gallery URLs (mounted at /)."""
from django.urls import path

from apps.dashboard import views

app_name = "dashboard"

urlpatterns = [
    path("", views.dashboard_home, name="home"),
    path("gallery/", views.gallery, name="gallery"),
    path("gallery/<slug:slug>/", views.gallery_detail, name="gallery_detail"),
]
