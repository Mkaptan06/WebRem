"""Tekrar hesaplamalarının takvim sınırı testleri."""
from datetime import datetime
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase

from apps.reminders.models import Reminder
from apps.reminders.recurrence import next_occurrence


class RecurrenceCalculationTests(SimpleTestCase):
    def setUp(self):
        self.tz = ZoneInfo("Europe/Istanbul")

    def test_daily_repeat_skips_a_time_that_has_already_passed(self):
        start_at = datetime(2026, 11, 28, 9, 0, tzinfo=self.tz)
        after = datetime(2026, 11, 28, 10, 0, tzinfo=self.tz)

        result = next_occurrence(
            start_at,
            Reminder.RecurrenceType.DAILY,
            after=after,
        )

        self.assertEqual(result, datetime(2026, 11, 29, 9, 0, tzinfo=self.tz))

    def test_weekly_repeat_selects_next_matching_weekday(self):
        start_at = datetime(2026, 11, 23, 9, 0, tzinfo=self.tz)
        after = datetime(2026, 11, 28, 10, 0, tzinfo=self.tz)

        result = next_occurrence(
            start_at,
            Reminder.RecurrenceType.WEEKLY,
            [0, 2],
            after=after,
        )

        self.assertEqual(result, datetime(2026, 11, 30, 9, 0, tzinfo=self.tz))

    def test_monthly_repeat_clamps_day_31_to_february_end(self):
        start_at = datetime(2025, 1, 31, 9, 0, tzinfo=self.tz)
        after = datetime(2025, 1, 31, 10, 0, tzinfo=self.tz)

        result = next_occurrence(
            start_at,
            Reminder.RecurrenceType.MONTHLY,
            after=after,
        )

        self.assertEqual(result, datetime(2025, 2, 28, 9, 0, tzinfo=self.tz))

    def test_yearly_repeat_clamps_february_29_in_non_leap_year(self):
        start_at = datetime(2024, 2, 29, 9, 0, tzinfo=self.tz)
        after = datetime(2024, 2, 29, 10, 0, tzinfo=self.tz)

        result = next_occurrence(
            start_at,
            Reminder.RecurrenceType.YEARLY,
            after=after,
        )

        self.assertEqual(result, datetime(2025, 2, 28, 9, 0, tzinfo=self.tz))
