"""Proje URL yönlendirmeleri."""
from django.contrib import admin
from django.urls import include, path

from apps.reminders import views as reminder_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("settings/", reminder_views.notification_settings, name="settings"),
    path("api/push/subscribe/", reminder_views.push_subscribe, name="push_subscribe"),
    path("api/push/unsubscribe/", reminder_views.push_unsubscribe, name="push_unsubscribe"),
    path("api/push/test/", reminder_views.push_test, name="push_test"),
    path(
        "internal/dispatch-reminders/",
        reminder_views.dispatch_reminders,
        name="dispatch_reminders",
    ),
    path("service-worker.js", reminder_views.service_worker, name="service_worker"),
    path("accounts/", include("apps.accounts.urls")),
    path("reminders/", include("apps.reminders.urls")),
    path("", include("apps.core.urls")),
]
