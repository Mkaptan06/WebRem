"""Proje URL yönlendirmeleri."""
from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("reminders/", include("apps.reminders.urls")),
    path("", include("apps.core.urls")),
]
