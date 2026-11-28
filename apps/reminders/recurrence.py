"""Tekrarlayan hatırlatıcıların ilk yaklaşan çalışma zamanını hesaplar."""
import calendar
from datetime import datetime, timedelta

from django.utils import timezone

from .models import Reminder


def next_occurrence(start_at, recurrence_type, recurrence_days=None, *, after=None):
    """Başlangıçtan itibaren ``after`` zamanından sonraki ilk çalışmayı döndürür."""
    after = after or timezone.now()
    if recurrence_type == Reminder.RecurrenceType.ONCE:
        return start_at

    local_after = timezone.localtime(after, start_at.tzinfo)
    start_date = start_at.date()

    if recurrence_type == Reminder.RecurrenceType.DAILY:
        day_offset = max(0, (local_after.date() - start_date).days)
        candidate = start_at + timedelta(days=day_offset)
        if candidate <= after:
            candidate += timedelta(days=1)
        return candidate

    if recurrence_type == Reminder.RecurrenceType.WEEKLY:
        weekdays = set(recurrence_days or [])
        if not weekdays:
            raise ValueError("Haftalık tekrar için en az bir gün gerekir.")

        day_offset = max(0, (local_after.date() - start_date).days - 7)
        scan_start = start_date + timedelta(days=day_offset)
        for offset in range(14):
            candidate_date = scan_start + timedelta(days=offset)
            candidate = datetime.combine(candidate_date, start_at.timetz())
            if (
                candidate_date >= start_date
                and candidate_date.weekday() in weekdays
                and candidate > after
            ):
                return candidate
        raise ValueError("Haftalık tekrar için yaklaşan çalışma zamanı bulunamadı.")

    if recurrence_type == Reminder.RecurrenceType.MONTHLY:
        month_offset = max(
            0,
            (local_after.year - start_at.year) * 12
            + local_after.month
            - start_at.month
            - 1,
        )
        start_month = start_at.year * 12 + start_at.month - 1
        for offset in range(month_offset, month_offset + 24):
            month_index = start_month + offset
            year, month_zero_based = divmod(month_index, 12)
            month = month_zero_based + 1
            day = min(start_at.day, calendar.monthrange(year, month)[1])
            candidate_date = start_date.replace(year=year, month=month, day=day)
            candidate = datetime.combine(candidate_date, start_at.timetz())
            if candidate > after:
                return candidate
        raise ValueError("Aylık tekrar için yaklaşan çalışma zamanı bulunamadı.")

    if recurrence_type == Reminder.RecurrenceType.YEARLY:
        first_year = max(start_at.year, local_after.year - 1)
        for year in range(first_year, first_year + 8):
            day = min(start_at.day, calendar.monthrange(year, start_at.month)[1])
            candidate_date = start_date.replace(year=year, day=day)
            candidate = datetime.combine(candidate_date, start_at.timetz())
            if candidate > after:
                return candidate
        raise ValueError("Yıllık tekrar için yaklaşan çalışma zamanı bulunamadı.")

    raise ValueError("Bilinmeyen tekrar türü.")
