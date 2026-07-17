"""
Root URL configuration.

Layout:
  /                     -> dashboard (login-protected)
  /clients/             -> API client manager
  /runner/              -> request runner
  /logs/                -> request logs
  /webhooks/            -> webhook providers, events & receive endpoints
  /dispatch/            -> idempotent dispatch events
  /jobs/                -> scheduled jobs
  /gallery/             -> integration templates
  /api/v1/              -> DRF browsable + JSON API
  /api/docs/            -> Swagger UI  |  /api/redoc/ -> ReDoc
  /admin/               -> Django admin
  /accounts/login,logout
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    # Authentication
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    # Dashboard + feature areas
    path("", include("apps.dashboard.urls")),
    path("", include("apps.integrations.urls")),
    path("webhooks/", include("apps.webhooks.urls")),
    path("dispatch/", include("apps.dispatcher.urls")),
    path("jobs/", include("apps.jobs.urls")),
    # REST API
    path("api/v1/", include("config.api_router")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
