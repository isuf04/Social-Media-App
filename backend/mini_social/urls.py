"""Root URL configuration for the MiniSocial API."""

from django.contrib import admin
from django.urls import include, path

from .views import HealthCheckView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", HealthCheckView.as_view(), name="health-check"),
    path("api/", include("accounts.urls")),
    path("api/", include("posts.urls")),
    path("api/", include("follows.urls")),
    path("api/", include("notifications.urls")),
]
