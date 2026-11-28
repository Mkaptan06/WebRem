"""Kullanıcıya ait hatırlatıcı sorguları."""
from django.shortcuts import get_object_or_404

from .models import Reminder


def get_user_reminders(user, *, status=None):
    reminders = Reminder.objects.filter(user=user)
    if status in Reminder.Status.values:
        reminders = reminders.filter(status=status)
    return reminders.order_by("next_run_at", "created_at")


def get_user_reminder(user, reminder_id):
    return get_object_or_404(Reminder, pk=reminder_id, user=user)


def get_upcoming_reminders(user):
    return get_user_reminders(user, status=Reminder.Status.ACTIVE)
