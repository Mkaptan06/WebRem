"""Hatırlatıcı yazma işlemleri ve kayıt sınırı."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from .models import Reminder


MAX_REMINDERS_PER_USER = 10
REMINDER_LIMIT_MESSAGE = (
    "En fazla 10 hatırlatıcı ekleyebilirsin. Yeni bir tane eklemek için "
    "mevcut hatırlatıcılarından birini sil."
)


class ReminderLimitReached(Exception):
    """Kullanıcının silinmemiş hatırlatıcı sınırına ulaştığını belirtir."""


@transaction.atomic
def create_reminder(user, cleaned_data):
    # Aynı kullanıcı için eşzamanlı kayıt isteklerini sıraya al.
    get_user_model().objects.select_for_update().only("pk").get(pk=user.pk)
    if Reminder.objects.filter(user_id=user.pk).count() >= MAX_REMINDERS_PER_USER:
        raise ReminderLimitReached(REMINDER_LIMIT_MESSAGE)

    reminder = Reminder(
        user=user,
        title=cleaned_data["title"],
        description=cleaned_data["description"],
        start_at=cleaned_data["start_at"],
        timezone=settings.TIME_ZONE,
        recurrence_type=cleaned_data["recurrence_type"],
        recurrence_days=cleaned_data["recurrence_days"],
        next_run_at=cleaned_data["next_run_at"],
    )
    reminder.save()
    return reminder


@transaction.atomic
def update_reminder(reminder, cleaned_data):
    reminder.title = cleaned_data["title"]
    reminder.description = cleaned_data["description"]
    reminder.start_at = cleaned_data["start_at"]
    reminder.next_run_at = cleaned_data["next_run_at"]
    reminder.recurrence_type = cleaned_data["recurrence_type"]
    reminder.recurrence_days = cleaned_data["recurrence_days"]
    reminder.timezone = settings.TIME_ZONE
    reminder.save()
    return reminder
