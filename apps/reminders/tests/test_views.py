"""Hatırlatıcı CRUD ve sahiplik testleri."""
from datetime import datetime, time, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.reminders.models import Reminder


class ReminderFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="ayse", password="StrongPass!923"
        )
        self.client.force_login(self.user)

    def future_payload(self, **updates):
        future = timezone.localtime(timezone.now() + timedelta(days=2))
        payload = {
            "title": "İlaç saatim",
            "description": "Kahvaltıdan sonra",
            "date": future.strftime("%Y-%m-%d"),
            "time": future.strftime("%H:%M"),
            "recurrence_type": "once",
        }
        payload.update(updates)
        return payload

    def make_reminder(self, user=None, title="Hatırlatıcı"):
        start_at = timezone.now() + timedelta(days=2)
        return Reminder.objects.create(
            user=user or self.user,
            title=title,
            description="",
            start_at=start_at,
            next_run_at=start_at,
        )

    def test_anonymous_user_cannot_open_reminder_pages(self):
        self.client.logout()

        response = self.client.get(reverse("reminders:list"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('reminders:list')}",
        )

    def test_create_stores_reminder_for_signed_in_user(self):
        response = self.client.post(
            reverse("reminders:create"), self.future_payload(), follow=True
        )

        self.assertRedirects(response, reverse("reminders:list"))
        reminder = Reminder.objects.get()
        self.assertEqual(reminder.user, self.user)
        self.assertEqual(reminder.title, "İlaç saatim")
        self.assertEqual(reminder.status, Reminder.Status.ACTIVE)
        self.assertEqual(reminder.next_run_at, reminder.start_at)
        self.assertContains(response, "Hatırlatıcın eklendi.")

    def test_create_rejects_past_date_and_time(self):
        past = timezone.localtime(timezone.now() - timedelta(hours=1))

        response = self.client.post(
            reverse("reminders:create"),
            self.future_payload(
                date=past.strftime("%Y-%m-%d"),
                time=past.strftime("%H:%M"),
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tek seferlik hatırlatıcı için ileri bir saat seç.")
        self.assertFalse(Reminder.objects.exists())

    def test_weekly_repeat_with_past_time_uses_next_selected_weekday(self):
        reminder_timezone = ZoneInfo("Europe/Istanbul")
        fixed_now = datetime(2026, 11, 28, 21, 54, tzinfo=reminder_timezone)
        next_weekday = (fixed_now.weekday() + 3) % 7
        next_run_date = fixed_now.date() + timedelta(days=3)
        expected_next_run = datetime.combine(
            next_run_date, time(20, 0), reminder_timezone
        )

        with patch("apps.reminders.forms.timezone.now", return_value=fixed_now):
            response = self.client.post(
                reverse("reminders:create"),
                {
                    "title": "Haftalık tekrar",
                    "description": "",
                    "date": fixed_now.strftime("%Y-%m-%d"),
                    "time": "20:00",
                    "recurrence_type": "weekly",
                    "recurrence_days": [str(fixed_now.weekday()), str(next_weekday)],
                },
            )

        self.assertRedirects(response, reverse("reminders:list"))
        reminder = Reminder.objects.get()
        self.assertEqual(reminder.start_at, datetime.combine(
            fixed_now.date(), time(20, 0), reminder_timezone
        ))
        self.assertEqual(reminder.next_run_at, expected_next_run)

    def test_one_time_repeat_still_rejects_a_past_time_today(self):
        reminder_timezone = ZoneInfo("Europe/Istanbul")
        fixed_now = datetime(2026, 11, 28, 21, 54, tzinfo=reminder_timezone)

        with patch("apps.reminders.forms.timezone.now", return_value=fixed_now):
            response = self.client.post(
                reverse("reminders:create"),
                {
                    "title": "Tek seferlik",
                    "description": "",
                    "date": fixed_now.strftime("%Y-%m-%d"),
                    "time": "20:00",
                    "recurrence_type": "once",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tek seferlik hatırlatıcı için ileri bir saat seç.")
        self.assertFalse(Reminder.objects.exists())

    def test_title_and_description_length_limits(self):
        valid_response = self.client.post(
            reverse("reminders:create"),
            self.future_payload(title="T" * 80, description="A" * 800),
        )
        self.assertRedirects(valid_response, reverse("reminders:list"))

        too_long_title = self.client.post(
            reverse("reminders:create"), self.future_payload(title="T" * 81)
        )
        self.assertEqual(too_long_title.status_code, 200)
        self.assertContains(too_long_title, "80 karakter")

        too_long_description = self.client.post(
            reverse("reminders:create"), self.future_payload(description="A" * 801)
        )
        self.assertEqual(too_long_description.status_code, 200)
        self.assertContains(too_long_description, "800 karakter")
        self.assertEqual(Reminder.objects.count(), 1)

    def test_weekly_repeat_requires_at_least_one_weekday(self):
        response = self.client.post(
            reverse("reminders:create"),
            self.future_payload(recurrence_type="weekly"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Haftalık tekrar için en az bir gün seç.")
        self.assertFalse(Reminder.objects.exists())

    def test_weekly_repeat_stores_selected_weekdays(self):
        response = self.client.post(
            reverse("reminders:create"),
            self.future_payload(recurrence_type="weekly", recurrence_days=["0", "2"]),
        )

        self.assertRedirects(response, reverse("reminders:list"))
        reminder = Reminder.objects.get()
        self.assertEqual(reminder.recurrence_days, [0, 2])
        self.assertEqual(reminder.recurrence_summary, "Her hafta · Pzt, Çar")

    def test_user_cannot_view_or_delete_another_users_reminder(self):
        other_user = User.objects.create_user(
            username="mehmet", password="StrongPass!923"
        )
        other_reminder = self.make_reminder(user=other_user, title="Özel kayıt")

        edit_response = self.client.get(
            reverse("reminders:edit", args=[other_reminder.pk])
        )
        delete_response = self.client.post(
            reverse("reminders:delete", args=[other_reminder.pk])
        )

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        self.assertTrue(Reminder.objects.filter(pk=other_reminder.pk).exists())

    def test_list_only_contains_signed_in_users_reminders(self):
        other_user = User.objects.create_user(
            username="mehmet", password="StrongPass!923"
        )
        self.make_reminder(title="Benim kaydım")
        self.make_reminder(user=other_user, title="Başkasının kaydı")

        response = self.client.get(reverse("reminders:list"))

        self.assertContains(response, "Benim kaydım")
        self.assertNotContains(response, "Başkasının kaydı")

    def test_reminder_limit_is_enforced_and_delete_makes_room(self):
        reminders = [self.make_reminder(title=f"Kayıt {index}") for index in range(10)]

        limit_response = self.client.post(
            reverse("reminders:create"), self.future_payload(title="On birinci")
        )
        self.assertEqual(limit_response.status_code, 400)
        self.assertContains(
            limit_response,
            "En fazla 10 hatırlatıcı ekleyebilirsin.",
            status_code=400,
        )
        self.assertEqual(Reminder.objects.filter(user=self.user).count(), 10)

        delete_response = self.client.post(
            reverse("reminders:delete", args=[reminders[0].pk]), follow=True
        )
        self.assertRedirects(delete_response, reverse("reminders:list"))
        self.assertEqual(Reminder.objects.filter(user=self.user).count(), 9)

        create_response = self.client.post(
            reverse("reminders:create"), self.future_payload(title="Yer açıldı")
        )
        self.assertRedirects(create_response, reverse("reminders:list"))
        self.assertEqual(Reminder.objects.filter(user=self.user).count(), 10)

    def test_delete_requires_post(self):
        reminder = self.make_reminder()

        response = self.client.get(reverse("reminders:delete", args=[reminder.pk]))

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Reminder.objects.filter(pk=reminder.pk).exists())

    def test_edit_updates_reminder_without_changing_owner(self):
        reminder = self.make_reminder()
        future = timezone.localtime(timezone.now() + timedelta(days=3))
        payload = {
            "title": "Güncellenmiş başlık",
            "description": "Yeni not",
            "date": future.strftime("%Y-%m-%d"),
            "time": future.strftime("%H:%M"),
            "recurrence_type": "daily",
        }

        response = self.client.post(
            reverse("reminders:edit", args=[reminder.pk]), payload, follow=True
        )

        self.assertRedirects(response, reverse("reminders:list"))
        reminder.refresh_from_db()
        self.assertEqual(reminder.user, self.user)
        self.assertEqual(reminder.title, "Güncellenmiş başlık")
        self.assertEqual(reminder.description, "Yeni not")
        self.assertEqual(reminder.recurrence_type, Reminder.RecurrenceType.DAILY)
