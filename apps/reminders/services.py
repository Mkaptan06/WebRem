"""Hatırlatıcı yazma işlemleri ve kayıt sınırı."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .models import NotificationDelivery, Reminder, ReminderOccurrence
from .recurrence import next_occurrence


MAX_REMINDERS_PER_USER = 10
REMINDER_LIMIT_MESSAGE = (
    "En fazla 10 hatırlatıcı ekleyebilirsin. Yeni bir tane eklemek için "
    "mevcut hatırlatıcılarından birini sil."
)


class ReminderLimitReached(Exception):
    """Kullanıcının silinmemiş hatırlatıcı sınırına ulaştığını belirtir."""


class NoPendingOccurrence(Exception):
    """Hatırlatıcının işlenebilir bir gerçekleşmesi olmadığını belirtir."""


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
    ReminderOccurrence.objects.create(
        reminder=reminder,
        scheduled_at=reminder.next_run_at,
    )
    return reminder


@transaction.atomic
def update_reminder(reminder, cleaned_data):
    reminder = Reminder.objects.select_for_update().get(
        pk=reminder.pk,
        user_id=reminder.user_id,
    )
    schedule_changed = (
        reminder.start_at.replace(second=0, microsecond=0)
        != cleaned_data["start_at"].replace(second=0, microsecond=0)
        or reminder.recurrence_type != cleaned_data["recurrence_type"]
        or reminder.recurrence_days != cleaned_data["recurrence_days"]
    )
    reminder.title = cleaned_data["title"]
    reminder.description = cleaned_data["description"]
    reminder.timezone = settings.TIME_ZONE
    if schedule_changed:
        now = timezone.now()
        pending_occurrences = ReminderOccurrence.objects.filter(
            reminder=reminder,
            status=ReminderOccurrence.Status.PENDING,
        )
        NotificationDelivery.objects.filter(
            occurrence__in=pending_occurrences,
            status__in=(
                NotificationDelivery.Status.QUEUED,
                NotificationDelivery.Status.PROCESSING,
            ),
        ).update(
            status=NotificationDelivery.Status.CANCELLED,
            updated_at=now,
        )
        pending_occurrences.update(
            status=ReminderOccurrence.Status.CANCELLED,
            acted_at=now,
            updated_at=now,
        )
        reminder.start_at = cleaned_data["start_at"]
        reminder.next_run_at = cleaned_data["next_run_at"]
        reminder.recurrence_type = cleaned_data["recurrence_type"]
        reminder.recurrence_days = cleaned_data["recurrence_days"]
        reminder.status = Reminder.Status.ACTIVE
    reminder.save()
    if schedule_changed:
        ReminderOccurrence.objects.create(
            reminder=reminder,
            scheduled_at=reminder.next_run_at,
        )
    return reminder


def _advance_to_next_occurrence(reminder, occurrence, *, now):
    after = max(now, occurrence.scheduled_at)
    next_run_at = next_occurrence(
        reminder.start_at,
        reminder.recurrence_type,
        reminder.recurrence_days,
        after=after,
    )
    reminder.next_run_at = next_run_at
    reminder.save(update_fields=("next_run_at", "updated_at"))
    ReminderOccurrence.objects.create(
        reminder=reminder,
        scheduled_at=next_run_at,
    )


@transaction.atomic
def record_occurrence_action(reminder, action, *, occurrence_id, snooze_until=None):
    reminder = Reminder.objects.select_for_update().get(
        pk=reminder.pk,
        user_id=reminder.user_id,
    )
    if reminder.status != Reminder.Status.ACTIVE:
        raise NoPendingOccurrence
    occurrence = (
        ReminderOccurrence.objects.select_for_update()
        .filter(
            pk=occurrence_id,
            reminder=reminder,
            status=ReminderOccurrence.Status.PENDING,
        )
        .first()
    )
    if occurrence is None:
        raise NoPendingOccurrence

    now = timezone.now()
    if action == ReminderOccurrence.Status.SNOOZED:
        if snooze_until is None or snooze_until <= now:
            raise ValueError("Erteleme için ileri bir tarih ve saat seç.")
        occurrence.status = ReminderOccurrence.Status.SNOOZED
        occurrence.effective_at = snooze_until
        occurrence.acted_at = now
        occurrence.save(
            update_fields=("status", "effective_at", "acted_at", "updated_at")
        )
        occurrence.notifications.filter(
            status__in=(
                NotificationDelivery.Status.QUEUED,
                NotificationDelivery.Status.PROCESSING,
            )
        ).update(
            status=NotificationDelivery.Status.CANCELLED,
            updated_at=now,
        )
        reminder.next_run_at = snooze_until
        reminder.save(update_fields=("next_run_at", "updated_at"))
        ReminderOccurrence.objects.create(
            reminder=reminder,
            scheduled_at=occurrence.scheduled_at,
            effective_at=snooze_until,
        )
        return reminder

    if action not in {
        ReminderOccurrence.Status.DONE,
        ReminderOccurrence.Status.NOT_DONE,
    }:
        raise ValueError("Geçersiz hatırlatıcı işlemi.")

    occurrence.status = action
    occurrence.acted_at = now
    occurrence.save(update_fields=("status", "acted_at", "updated_at"))
    occurrence.notifications.filter(
        status__in=(
            NotificationDelivery.Status.QUEUED,
            NotificationDelivery.Status.PROCESSING,
        )
    ).update(
        status=NotificationDelivery.Status.CANCELLED,
        updated_at=now,
    )

    if reminder.recurrence_type == Reminder.RecurrenceType.ONCE:
        if action == ReminderOccurrence.Status.DONE:
            reminder.status = Reminder.Status.COMPLETED
            reminder.save(update_fields=("status", "updated_at"))
        return reminder

    _advance_to_next_occurrence(reminder, occurrence, now=now)
    return reminder
