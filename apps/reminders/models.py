"""Kullanıcı hatırlatıcılarının veri modeli."""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


WEEKDAY_LABELS = {
    0: "Pzt",
    1: "Sal",
    2: "Çar",
    3: "Per",
    4: "Cum",
    5: "Cmt",
    6: "Paz",
}


class Reminder(models.Model):
    class RecurrenceType(models.TextChoices):
        ONCE = "once", "Tek seferlik"
        DAILY = "daily", "Her gün"
        WEEKLY = "weekly", "Her hafta"
        MONTHLY = "monthly", "Her ay"
        YEARLY = "yearly", "Her yıl"

    class Status(models.TextChoices):
        ACTIVE = "active", "Aktif"
        COMPLETED = "completed", "Tamamlandı"
        PAUSED = "paused", "Pasif"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reminders",
    )
    title = models.CharField(max_length=80)
    description = models.TextField(blank=True, max_length=800)
    start_at = models.DateTimeField()
    timezone = models.CharField(max_length=64, default=settings.TIME_ZONE)
    recurrence_type = models.CharField(
        max_length=10,
        choices=RecurrenceType.choices,
        default=RecurrenceType.ONCE,
    )
    recurrence_days = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    next_run_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("next_run_at", "created_at")
        indexes = [
            models.Index(
                fields=("user", "status", "next_run_at"),
                name="rem_user_status_next_idx",
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def is_overdue(self):
        return self.status == self.Status.ACTIVE and self.next_run_at < timezone.now()

    @property
    def recurrence_summary(self):
        if self.recurrence_type == self.RecurrenceType.WEEKLY:
            weekdays = ", ".join(
                WEEKDAY_LABELS[day]
                for day in sorted(self.recurrence_days)
                if day in WEEKDAY_LABELS
            )
            return f"Her hafta · {weekdays}"
        return self.get_recurrence_type_display()

    def clean(self):
        super().clean()

        if self.start_at and not timezone.is_aware(self.start_at):
            raise ValidationError(
                {"start_at": "Tarih ve saat bilgisi saat dilimi içermelidir."}
            )
        if self.next_run_at and not timezone.is_aware(self.next_run_at):
            raise ValidationError(
                {"next_run_at": "Sonraki çalışma zamanı saat dilimi içermelidir."}
            )

        if self.recurrence_type == self.RecurrenceType.WEEKLY:
            if not self.recurrence_days:
                raise ValidationError(
                    {"recurrence_days": "Haftalık tekrar için en az bir gün seç."}
                )
            if any(day not in WEEKDAY_LABELS for day in self.recurrence_days):
                raise ValidationError(
                    {"recurrence_days": "Geçersiz haftanın günü seçildi."}
                )
        elif self.recurrence_days:
            raise ValidationError(
                {
                    "recurrence_days": (
                        "Haftanın günleri yalnızca haftalık tekrarda seçilebilir."
                    )
                }
            )

        try:
            ZoneInfo(self.timezone)
        except (TypeError, ZoneInfoNotFoundError):
            raise ValidationError(
                {"timezone": "Geçerli bir saat dilimi seçilmelidir."}
            ) from None

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class ReminderOccurrence(models.Model):
    """Tek bir planlı çalışmanın ve kullanıcı işleminin geçmişi."""

    class Status(models.TextChoices):
        PENDING = "pending", "Bekliyor"
        DONE = "done", "Yapıldı"
        NOT_DONE = "not_done", "Yapılmadı"
        SNOOZED = "snoozed", "Ertelendi"
        CANCELLED = "cancelled", "İptal edildi"

    reminder = models.ForeignKey(
        Reminder,
        on_delete=models.CASCADE,
        related_name="occurrences",
    )
    scheduled_at = models.DateTimeField()
    effective_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING,
    )
    acted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("scheduled_at", "created_at")
        indexes = [
            models.Index(
                fields=("reminder", "status", "created_at"),
                name="occ_rem_status_created_idx",
            ),
        ]

    def __str__(self):
        return f"{self.reminder}: {self.get_status_display()}"

    def clean(self):
        super().clean()
        for field in ("scheduled_at", "effective_at", "acted_at"):
            value = getattr(self, field)
            if value and not timezone.is_aware(value):
                raise ValidationError(
                    {field: "Tarih ve saat bilgisi saat dilimi içermelidir."}
                )


class PushSubscription(models.Model):
    """Bir kullanıcının tarayıcı Web Push aboneliği."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="push_subscriptions",
    )
    endpoint = models.TextField()
    endpoint_hash = models.CharField(max_length=64, unique=True)
    keys = models.JSONField(default=dict)
    user_agent = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(
                fields=("user", "is_active"),
                name="push_sub_user_active_idx",
            ),
        ]

    def __str__(self):
        return f"Web Push aboneliği ({self.user_id})"


class NotificationDelivery(models.Model):
    """Tek bir hatırlatıcı tekrarı için idempotent push gönderimi."""

    class Status(models.TextChoices):
        QUEUED = "queued", "Kuyrukta"
        PROCESSING = "processing", "Gönderiliyor"
        SENT = "sent", "Gönderildi"
        FAILED = "failed", "Başarısız"
        CANCELLED = "cancelled", "İptal edildi"

    occurrence = models.ForeignKey(
        ReminderOccurrence,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    subscription = models.ForeignKey(
        PushSubscription,
        on_delete=models.CASCADE,
        related_name="deliveries",
    )
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.QUEUED,
    )
    attempts = models.PositiveSmallIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now)
    sent_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("occurrence", "subscription"),
                name="notify_occ_sub_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=("status", "next_attempt_at"),
                name="notify_status_next_idx",
            ),
        ]

    def __str__(self):
        return f"{self.occurrence_id}: {self.get_status_display()}"
