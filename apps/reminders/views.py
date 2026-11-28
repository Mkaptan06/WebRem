"""Hatırlatıcı HTTP akışları."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .forms import ReminderForm
from .models import Reminder
from .selectors import get_user_reminder, get_user_reminders
from .services import (
    MAX_REMINDERS_PER_USER,
    REMINDER_LIMIT_MESSAGE,
    ReminderLimitReached,
    create_reminder,
    update_reminder,
)


@login_required
def reminder_list(request: HttpRequest) -> HttpResponse:
    selected_status = request.GET.get("status", "all")
    status_filter = selected_status if selected_status in Reminder.Status.values else None
    reminders = get_user_reminders(request.user, status=status_filter)
    total_count = get_user_reminders(request.user).count()
    return render(
        request,
        "reminders/list.html",
        {
            "reminders": reminders,
            "selected_status": selected_status if status_filter else "all",
            "total_count": total_count,
            "can_create": total_count < MAX_REMINDERS_PER_USER,
            "limit_message": REMINDER_LIMIT_MESSAGE,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def reminder_create(request: HttpRequest) -> HttpResponse:
    form = ReminderForm(data=request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            create_reminder(request.user, form.cleaned_data)
        except ReminderLimitReached as error:
            form.add_error(None, str(error))
            return render(
                request,
                "reminders/form.html",
                {"form": form, "is_edit": False},
                status=400,
            )
        messages.success(request, "Hatırlatıcın eklendi.")
        return redirect("reminders:list")

    return render(
        request,
        "reminders/form.html",
        {"form": form, "is_edit": False},
    )


@login_required
@require_http_methods(["GET", "POST"])
def reminder_edit(request: HttpRequest, reminder_id: int) -> HttpResponse:
    reminder = get_user_reminder(request.user, reminder_id)
    form = ReminderForm(
        data=request.POST if request.method == "POST" else None,
        instance=reminder,
    )
    if request.method == "POST" and form.is_valid():
        update_reminder(reminder, form.cleaned_data)
        messages.success(request, "Hatırlatıcın güncellendi.")
        return redirect("reminders:list")

    return render(
        request,
        "reminders/form.html",
        {"form": form, "is_edit": True, "reminder": reminder},
    )


@login_required
@require_POST
def reminder_delete(request: HttpRequest, reminder_id: int) -> HttpResponse:
    reminder = get_user_reminder(request.user, reminder_id)
    reminder.delete()
    messages.success(request, "Hatırlatıcın silindi.")
    return redirect("reminders:list")
