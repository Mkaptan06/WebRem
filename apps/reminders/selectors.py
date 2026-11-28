"""Kullanıcıya ait hatırlatıcı sorguları."""
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404

from .models import Reminder, ReminderOccurrence


def get_user_reminders(user, *, status=None):
    reminders = Reminder.objects.filter(user=user)
    if status in Reminder.Status.values:
        reminders = reminders.filter(status=status)
    return reminders.prefetch_related(
        Prefetch(
            "occurrences",
            queryset=ReminderOccurrence.objects.filter(
                status=ReminderOccurrence.Status.PENDING
            ).order_by("-created_at", "-pk"),
            to_attr="pending_occurrences",
        )
    ).order_by("next_run_at", "created_at")


def get_user_reminder(user, reminder_id):
    return get_object_or_404(Reminder, pk=reminder_id, user=user)


def get_upcoming_reminders(user):
    return get_user_reminders(user, status=Reminder.Status.ACTIVE)
