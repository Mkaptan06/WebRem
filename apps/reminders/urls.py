"""Hatırlatıcı ekranı ve işlem adresleri."""
from django.urls import path

from . import views


app_name = "reminders"
urlpatterns = [
    path("", views.reminder_list, name="list"),
    path("new/", views.reminder_create, name="create"),
    path("<int:reminder_id>/edit/", views.reminder_edit, name="edit"),
    path("<int:reminder_id>/delete/", views.reminder_delete, name="delete"),
]
