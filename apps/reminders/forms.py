"""Hatırlatıcı oluşturma ve düzenleme doğrulamaları."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django import forms
from django.conf import settings
from django.utils import timezone

from .models import Reminder, WEEKDAY_LABELS
from .recurrence import next_occurrence


class ReminderForm(forms.Form):
    WEEKDAY_CHOICES = [(str(day), label) for day, label in WEEKDAY_LABELS.items()]

    title = forms.CharField(
        label="Başlık",
        max_length=80,
        widget=forms.TextInput(
            attrs={"maxlength": 80, "autocomplete": "off", "data-counter": "title"}
        ),
    )
    description = forms.CharField(
        label="Açıklama",
        max_length=800,
        required=False,
        widget=forms.Textarea(
            attrs={"rows": 4, "maxlength": 800, "data-counter": "description"}
        ),
    )
    date = forms.DateField(
        label="Tarih",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        input_formats=["%Y-%m-%d"],
    )
    time = forms.TimeField(
        label="Saat",
        widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        input_formats=["%H:%M"],
    )
    recurrence_type = forms.ChoiceField(
        label="Tekrar",
        choices=Reminder.RecurrenceType.choices,
        initial=Reminder.RecurrenceType.ONCE,
    )
    recurrence_days = forms.MultipleChoiceField(
        label="Tekrar günleri",
        choices=WEEKDAY_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, instance=None, **kwargs):
        self.instance = instance
        super().__init__(*args, **kwargs)
        reminder_timezone = ZoneInfo(
            instance.timezone if instance else settings.TIME_ZONE
        )
        local_now = timezone.localtime(timezone.now(), reminder_timezone)
        self.today_date = local_now.strftime("%Y-%m-%d")
        self.now_time = local_now.strftime("%H:%M")
        self.original_date = ""
        self.original_time = ""
        self.fields["date"].widget.attrs["min"] = self.today_date

        if instance is not None:
            local_start = timezone.localtime(instance.start_at, reminder_timezone)
            self.original_date = local_start.strftime("%Y-%m-%d")
            self.original_time = local_start.strftime("%H:%M")
            # Eski kaydın tarihi geçmiş olsa bile başlık gibi alanlar düzenlenebilsin.
            if self.original_date < self.today_date:
                self.fields["date"].widget.attrs["min"] = self.original_date
            self.initial.update(
                {
                    "title": instance.title,
                    "description": instance.description,
                    "date": local_start.date(),
                    "time": local_start.time().replace(tzinfo=None),
                    "recurrence_type": instance.recurrence_type,
                    "recurrence_days": [str(day) for day in instance.recurrence_days],
                }
            )

    def clean(self):
        cleaned_data = super().clean()
        reminder_date = cleaned_data.get("date")
        reminder_time = cleaned_data.get("time")
        recurrence_type = cleaned_data.get("recurrence_type")
        recurrence_days = cleaned_data.get("recurrence_days", [])

        if reminder_date is None or reminder_time is None:
            return cleaned_data

        reminder_timezone = ZoneInfo(
            self.instance.timezone if self.instance else settings.TIME_ZONE
        )
        start_at = timezone.make_aware(
            datetime.combine(reminder_date, reminder_time), reminder_timezone
        )
        now = timezone.now()
        unchanged_start = (
            self.instance is not None
            and start_at.replace(second=0, microsecond=0)
            == self.instance.start_at.replace(second=0, microsecond=0)
        )
        local_today = timezone.localtime(now, reminder_timezone).date()
        if reminder_date < local_today and not unchanged_start:
            self.add_error("date", "Geçmiş bir tarih ve saat seçemezsin.")

        if recurrence_type == Reminder.RecurrenceType.WEEKLY:
            if not recurrence_days:
                self.add_error(
                    "recurrence_days",
                    "Haftalık tekrar için en az bir gün seç.",
                )
            cleaned_data["recurrence_days"] = [int(day) for day in recurrence_days]
        else:
            cleaned_data["recurrence_days"] = []

        cleaned_data["start_at"] = start_at
        if (
            recurrence_type == Reminder.RecurrenceType.ONCE
            and start_at <= now
            and not unchanged_start
        ):
            self.add_error("time", "Tek seferlik hatırlatıcı için ileri bir saat seç.")

        if recurrence_type and (
            recurrence_type != Reminder.RecurrenceType.WEEKLY or recurrence_days
        ):
            cleaned_data["next_run_at"] = next_occurrence(
                start_at,
                recurrence_type,
                cleaned_data["recurrence_days"],
                after=now,
            )
        return cleaned_data


class SnoozeForm(forms.Form):
    date = forms.DateField(
        label="Yeni tarih",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        input_formats=["%Y-%m-%d"],
    )
    time = forms.TimeField(
        label="Yeni saat",
        widget=forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        input_formats=["%H:%M"],
    )

    def __init__(self, *args, reminder, **kwargs):
        self.reminder = reminder
        super().__init__(*args, **kwargs)
        reminder_timezone = ZoneInfo(reminder.timezone)
        suggested_time = timezone.localtime(
            timezone.now() + timedelta(hours=1), reminder_timezone
        )
        self.fields["date"].initial = suggested_time.date()
        self.fields["date"].widget.attrs["min"] = timezone.localtime(
            timezone.now(), reminder_timezone
        ).strftime("%Y-%m-%d")
        self.fields["time"].initial = suggested_time.strftime("%H:%M")

    def clean(self):
        cleaned_data = super().clean()
        selected_date = cleaned_data.get("date")
        selected_time = cleaned_data.get("time")
        if selected_date is None or selected_time is None:
            return cleaned_data

        reminder_timezone = ZoneInfo(self.reminder.timezone)
        snooze_until = timezone.make_aware(
            datetime.combine(selected_date, selected_time), reminder_timezone
        )
        if snooze_until <= timezone.now():
            self.add_error("time", "Erteleme için ileri bir tarih ve saat seç.")
        cleaned_data["snooze_until"] = snooze_until
        return cleaned_data
