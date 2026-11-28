"""Hatırlatıcı ekranı ve işlem adresleri."""
from django.urls import path

from . import views


app_name = "reminders"
urlpatterns = [
    path("", views.reminder_list, name="list"),
    path("new/", views.reminder_create, name="create"),
    path("<int:reminder_id>/edit/", views.reminder_edit, name="edit"),
    path("<int:reminder_id>/delete/", views.reminder_delete, name="delete"),
    path("<int:reminder_id>/done/", views.reminder_done, name="done"),
    path("<int:reminder_id>/not-done/", views.reminder_not_done, name="not_done"),
    path("<int:reminder_id>/snooze/", views.reminder_snooze, name="snooze"),
    path("<int:reminder_id>/history/", views.reminder_history, name="history"),
]
