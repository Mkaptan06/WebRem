"""Web Push sağlayıcısı ve idempotent hatırlatıcı gönderim kuyruğu."""
import json
import logging
from datetime import timedelta
from typing import Protocol

from django.conf import settings
from django.db import transaction
from django.db.models import DateTimeField, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import (
    NotificationDelivery,
    PushSubscription,
    Reminder,
    ReminderOccurrence,
)


logger = logging.getLogger(__name__)
DUE_LOOKBACK = timedelta(minutes=15)
PROCESSING_LEASE = timedelta(minutes=5)
MAX_ATTEMPTS = 5
MAX_DELIVERIES_PER_RUN = 2
RETRY_DELAYS = (
    timedelta(minutes=1),
    timedelta(minutes=5),
    timedelta(minutes=15),
    timedelta(minutes=60),
)


class NotificationProvider(Protocol):
    """Bildirim sağlayıcılarının uygulaması gereken arayüz."""

    def send(self, subscription: PushSubscription, payload: dict) -> None: ...


class NotificationsNotConfigured(RuntimeError):
    """Web Push kapalı veya yapılandırılmamış."""


class WebPushProvider:
    """VAPID ile tarayıcı push servisine şifreli bildirim gönderir."""

    def send(self, subscription: PushSubscription, payload: dict) -> None:
        if not settings.WEB_PUSH_ENABLED or not settings.WEB_PUSH_CONFIGURED:
            raise NotificationsNotConfigured

        from pywebpush import webpush

        webpush(
            subscription_info={
                "endpoint": subscription.endpoint,
                "keys": subscription.keys,
            },
            data=json.dumps(payload, ensure_ascii=False),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": settings.VAPID_CLAIMS_EMAIL},
            ttl=3600,
            timeout=4,
        )


def _notification_payload(delivery: NotificationDelivery) -> dict:
    reminder = delivery.occurrence.reminder
    return {
        "title": "Webrem hatırlatıcısı",
        "body": reminder.title,
        "tag": f"webrem-{delivery.occurrence_id}",
        "url": f"/reminders/{reminder.pk}/history/",
    }


def _queue_due_deliveries(now):
    earliest = now - DUE_LOOKBACK
    due_occurrences = (
        ReminderOccurrence.objects.annotate(
            due_at=Coalesce(
                "effective_at",
                "scheduled_at",
                output_field=DateTimeField(),
            )
        )
        .filter(
            status=ReminderOccurrence.Status.PENDING,
            reminder__status=Reminder.Status.ACTIVE,
            due_at__lte=now,
            due_at__gte=earliest,
        )
        .select_related("reminder")
        .order_by("due_at", "pk")
    )
    queued = 0
    with transaction.atomic():
        for occurrence in due_occurrences:
            subscriptions = PushSubscription.objects.filter(
                user_id=occurrence.reminder.user_id,
                is_active=True,
            )
            for subscription in subscriptions:
                _, created = NotificationDelivery.objects.get_or_create(
                    occurrence=occurrence,
                    subscription=subscription,
                    defaults={
                        "status": NotificationDelivery.Status.QUEUED,
                        "next_attempt_at": now,
                    },
                )
                queued += int(created)
    return queued


def _claim_due_deliveries(now):
    reclaim_before = now - PROCESSING_LEASE
    eligible = Q(
        status=NotificationDelivery.Status.QUEUED,
        next_attempt_at__lte=now,
    ) | Q(
        status=NotificationDelivery.Status.PROCESSING,
        updated_at__lte=reclaim_before,
    )
    with transaction.atomic():
        deliveries = list(
            NotificationDelivery.objects.filter(eligible)
            .select_related("occurrence__reminder", "subscription")
            .order_by("next_attempt_at", "pk")
            .select_for_update(skip_locked=True)[:MAX_DELIVERIES_PER_RUN]
        )
        for delivery in deliveries:
            delivery.status = NotificationDelivery.Status.PROCESSING
            delivery.attempts += 1
            delivery.updated_at = now
        NotificationDelivery.objects.bulk_update(
            deliveries,
            ("status", "attempts", "updated_at"),
        )
    return deliveries


def _response_status(exception):
    response = getattr(exception, "response", None)
    return getattr(response, "status_code", None)


def _record_failure(delivery, exception, *, now):
    delivery.refresh_from_db(fields=("status",))
    if delivery.status != NotificationDelivery.Status.PROCESSING:
        return
    status_code = _response_status(exception)
    expired = status_code in (404, 410)
    if expired:
        PushSubscription.objects.filter(pk=delivery.subscription_id).update(
            is_active=False,
            updated_at=now,
        )
        NotificationDelivery.objects.filter(
            subscription_id=delivery.subscription_id,
            status__in=(
                NotificationDelivery.Status.QUEUED,
                NotificationDelivery.Status.PROCESSING,
            ),
        ).exclude(pk=delivery.pk).update(
            status=NotificationDelivery.Status.CANCELLED,
            updated_at=now,
        )

    if expired or delivery.attempts >= MAX_ATTEMPTS:
        delivery.status = NotificationDelivery.Status.FAILED
    else:
        delivery.status = NotificationDelivery.Status.QUEUED
        delay_index = min(delivery.attempts - 1, len(RETRY_DELAYS) - 1)
        delivery.next_attempt_at = now + RETRY_DELAYS[delay_index]

    delivery.last_error = (
        f"Push endpoint HTTP {status_code}"
        if status_code
        else f"Push delivery failed ({type(exception).__name__})"
    )[:160]
    delivery.updated_at = now
    delivery.save(
        update_fields=("status", "next_attempt_at", "last_error", "updated_at")
    )
    logger.warning(
        "Web Push delivery failed: delivery_id=%s status=%s error_type=%s",
        delivery.pk,
        status_code,
        type(exception).__name__,
    )


def dispatch_due_notifications(*, now=None, provider=None) -> dict:
    """Kuyruktaki push'ları güvenli ve tekrar çağrılabilir biçimde gönderir."""
    now = now or timezone.now()
    provider = provider or WebPushProvider()
    queued = _queue_due_deliveries(now)
    sent = 0
    failed = 0
    retried = 0

    for delivery in _claim_due_deliveries(now):
        if not NotificationDelivery.objects.filter(
            pk=delivery.pk,
            status=NotificationDelivery.Status.PROCESSING,
        ).exists():
            continue
        try:
            provider.send(delivery.subscription, _notification_payload(delivery))
        except Exception as exception:
            _record_failure(delivery, exception, now=timezone.now())
            if delivery.status == NotificationDelivery.Status.CANCELLED:
                continue
            if delivery.status == NotificationDelivery.Status.QUEUED:
                retried += 1
            else:
                failed += 1
        else:
            sent_at = timezone.now()
            NotificationDelivery.objects.filter(pk=delivery.pk).update(
                status=NotificationDelivery.Status.SENT,
                sent_at=sent_at,
                last_error="",
                updated_at=sent_at,
            )
            sent += 1

    return {
        "queued": queued,
        "sent": sent,
        "retried": retried,
        "failed": failed,
    }
