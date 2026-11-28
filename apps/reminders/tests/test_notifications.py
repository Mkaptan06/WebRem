"""Web Push kaydı ve zamanlanmış gönderim kontrolleri."""
import hashlib
import json
from io import StringIO
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid
from py_vapid.utils import b64urlencode

from apps.reminders.models import (
    NotificationDelivery,
    PushSubscription,
    Reminder,
    ReminderOccurrence,
)
from apps.reminders.notifications import dispatch_due_notifications
from apps.reminders.services import record_occurrence_action, update_reminder


class FakeProvider:
    def __init__(self, error=None):
        self.error = error
        self.sent = []

    def send(self, subscription, payload):
        if self.error:
            raise self.error
        self.sent.append((subscription.pk, payload))


class PushSubscriptionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="deniz", password="StrongPass!923"
        )
        self.client.force_login(self.user)

    @override_settings(WEB_PUSH_CONFIGURED=True)
    def test_subscribe_stores_owner_scoped_browser_subscription(self):
        endpoint = "https://updates.push.services.mozilla.com/push/v1/example"
        payload = {
            "endpoint": endpoint,
            "keys": {"p256dh": "public-key-value", "auth": "auth-key-value"},
        }

        response = self.client.post(
            reverse("push_subscribe"),
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        subscription = PushSubscription.objects.get()
        self.assertEqual(subscription.user, self.user)
        self.assertEqual(
            subscription.endpoint_hash,
            hashlib.sha256(endpoint.encode()).hexdigest(),
        )
        self.assertTrue(subscription.is_active)

    @override_settings(WEB_PUSH_CONFIGURED=True)
    def test_subscribe_rejects_non_https_and_malformed_payloads(self):
        response = self.client.post(
            reverse("push_subscribe"),
            data=json.dumps(
                {
                    "endpoint": "http://push.example.test/subscription",
                    "keys": {"p256dh": "public-key-value", "auth": "auth-key-value"},
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(PushSubscription.objects.exists())

    def test_unsubscribe_only_deactivates_the_signed_in_users_endpoint(self):
        own_endpoint = "https://updates.push.services.mozilla.com/push/v1/own"
        other_endpoint = "https://updates.push.services.mozilla.com/push/v1/other"
        own = PushSubscription.objects.create(
            user=self.user,
            endpoint=own_endpoint,
            endpoint_hash=hashlib.sha256(own_endpoint.encode()).hexdigest(),
            keys={"p256dh": "public-key-value", "auth": "auth-key-value"},
        )
        other_user = User.objects.create_user(
            username="other", password="StrongPass!923"
        )
        other = PushSubscription.objects.create(
            user=other_user,
            endpoint=other_endpoint,
            endpoint_hash=hashlib.sha256(other_endpoint.encode()).hexdigest(),
            keys={"p256dh": "public-key-value", "auth": "auth-key-value"},
        )

        response = self.client.post(
            reverse("push_unsubscribe"),
            data=json.dumps({"endpoint": own_endpoint}),
            content_type="application/json",
        )

        own.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertFalse(own.is_active)
        self.assertTrue(other.is_active)

    def test_anonymous_subscription_request_requires_login(self):
        self.client.logout()

        response = self.client.post(
            reverse("push_subscribe"),
            data="{}",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 302)

    def test_notification_settings_screen_explains_unconfigured_state(self):
        response = self.client.get(reverse("settings"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Push bildirimleri henüz sunucuda yapılandırılmamış")

    def test_service_worker_is_available_for_root_scope(self):
        response = self.client.get(reverse("service_worker"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Service-Worker-Allowed"], "/")
        self.assertContains(response, "showNotification")

    @override_settings(
        CRON_SECRET="dispatch-secret-0123456789abcdef-0123456789abcdef",
        WEB_PUSH_CONFIGURED=True,
    )
    def test_dispatch_endpoint_rejects_wrong_secret(self):
        response = self.client.post(
            reverse("dispatch_reminders"),
            data="{}",
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer wrong-secret",
        )

        self.assertEqual(response.status_code, 401)

    @override_settings(CRON_SECRET="", WEB_PUSH_CONFIGURED=True)
    def test_dispatch_endpoint_fails_closed_without_secret(self):
        response = self.client.post(
            reverse("dispatch_reminders"),
            data="{}",
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer anything",
        )

        self.assertEqual(response.status_code, 503)

    @override_settings(
        CRON_SECRET="dispatch-secret-0123456789abcdef-0123456789abcdef",
        WEB_PUSH_CONFIGURED=True,
    )
    def test_dispatch_endpoint_accepts_valid_secret(self):
        response = self.client.post(
            reverse("dispatch_reminders"),
            data="{}",
            content_type="application/json",
            HTTP_AUTHORIZATION=(
                "Bearer dispatch-secret-0123456789abcdef-0123456789abcdef"
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"queued": 0, "sent": 0, "retried": 0, "failed": 0},
        )


class NotificationDispatchTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="ece", password="StrongPass!923"
        )
        self.now = timezone.now().replace(second=0, microsecond=0)
        scheduled_at = self.now - timedelta(minutes=2)
        self.reminder = Reminder.objects.create(
            user=self.user,
            title="Su iç",
            description="",
            start_at=scheduled_at,
            next_run_at=scheduled_at,
            recurrence_type=Reminder.RecurrenceType.DAILY,
            timezone="Europe/Istanbul",
        )
        self.occurrence = ReminderOccurrence.objects.create(
            reminder=self.reminder,
            scheduled_at=scheduled_at,
        )
        endpoint = "https://updates.push.services.mozilla.com/push/v1/dispatch"
        self.subscription = PushSubscription.objects.create(
            user=self.user,
            endpoint=endpoint,
            endpoint_hash=hashlib.sha256(endpoint.encode()).hexdigest(),
            keys={"p256dh": "public-key-value", "auth": "auth-key-value"},
        )

    def test_dispatch_is_idempotent_and_sends_once(self):
        provider = FakeProvider()

        first_result = dispatch_due_notifications(now=self.now, provider=provider)
        second_result = dispatch_due_notifications(now=self.now, provider=provider)

        self.assertEqual(first_result["queued"], 1)
        self.assertEqual(first_result["sent"], 1)
        self.assertEqual(second_result["queued"], 0)
        self.assertEqual(second_result["sent"], 0)
        self.assertEqual(len(provider.sent), 1)
        self.assertEqual(
            NotificationDelivery.objects.get().status,
            NotificationDelivery.Status.SENT,
        )
        self.assertEqual(provider.sent[0][1]["tag"], f"webrem-{self.occurrence.pk}")

    def test_transient_provider_error_is_scheduled_for_retry(self):
        error = RuntimeError("temporary push failure")
        error.response = SimpleNamespace(status_code=503)
        provider = FakeProvider(error=error)

        with patch("apps.reminders.notifications.timezone.now", return_value=self.now):
            result = dispatch_due_notifications(now=self.now, provider=provider)

        delivery = NotificationDelivery.objects.get()
        self.assertEqual(result["retried"], 1)
        self.assertEqual(delivery.status, NotificationDelivery.Status.QUEUED)
        self.assertEqual(delivery.attempts, 1)
        self.assertEqual(delivery.next_attempt_at, self.now + timedelta(minutes=1))
        self.assertNotIn(self.subscription.endpoint, delivery.last_error)

    def test_repeated_dispatch_does_not_duplicate_queued_delivery(self):
        with patch("apps.reminders.notifications.timezone.now", return_value=self.now):
            first = dispatch_due_notifications(
                now=self.now,
                provider=FakeProvider(error=RuntimeError("network unavailable")),
            )
        delivery_id = NotificationDelivery.objects.get().pk

        second = dispatch_due_notifications(now=self.now, provider=FakeProvider())

        self.assertEqual(first["retried"], 1)
        self.assertEqual(second["queued"], 0)
        self.assertEqual(NotificationDelivery.objects.count(), 1)
        self.assertEqual(NotificationDelivery.objects.get().pk, delivery_id)

    def test_expired_push_endpoint_is_deactivated_without_retry(self):
        error = RuntimeError("expired endpoint")
        error.response = SimpleNamespace(status_code=410)
        provider = FakeProvider(error=error)

        with patch("apps.reminders.notifications.timezone.now", return_value=self.now):
            result = dispatch_due_notifications(now=self.now, provider=provider)

        self.subscription.refresh_from_db()
        delivery = NotificationDelivery.objects.get()
        self.assertFalse(self.subscription.is_active)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(delivery.status, NotificationDelivery.Status.FAILED)

    def test_user_action_cancels_an_unsent_notification(self):
        delivery = NotificationDelivery.objects.create(
            occurrence=self.occurrence,
            subscription=self.subscription,
            status=NotificationDelivery.Status.QUEUED,
        )

        with patch("apps.reminders.services.timezone.now", return_value=self.now):
            record_occurrence_action(
                self.reminder,
                ReminderOccurrence.Status.DONE,
                occurrence_id=self.occurrence.pk,
            )

        delivery.refresh_from_db()
        self.assertEqual(delivery.status, NotificationDelivery.Status.CANCELLED)

    def test_rescheduling_cancels_notifications_for_the_old_occurrence(self):
        delivery = NotificationDelivery.objects.create(
            occurrence=self.occurrence,
            subscription=self.subscription,
            status=NotificationDelivery.Status.QUEUED,
        )
        new_start = self.now + timedelta(days=3)

        update_reminder(
            self.reminder,
            {
                "title": self.reminder.title,
                "description": self.reminder.description,
                "start_at": new_start,
                "next_run_at": new_start,
                "recurrence_type": Reminder.RecurrenceType.ONCE,
                "recurrence_days": [],
            },
        )

        delivery.refresh_from_db()
        self.assertEqual(delivery.status, NotificationDelivery.Status.CANCELLED)


class VapidKeyCommandTests(TestCase):
    def test_generated_environment_values_round_trip(self):
        output = StringIO()

        call_command("generate_vapid_keys", stdout=output)

        values = dict(
            line.split("=", 1)
            for line in output.getvalue().splitlines()
            if line.startswith(("VAPID_PUBLIC_KEY=", "VAPID_PRIVATE_KEY="))
        )
        private_key = Vapid.from_string(values["VAPID_PRIVATE_KEY"])
        derived_public = b64urlencode(
            private_key.public_key.public_bytes(
                serialization.Encoding.X962,
                serialization.PublicFormat.UncompressedPoint,
            )
        )

        self.assertEqual(values["VAPID_PUBLIC_KEY"], derived_public)
