"""Hatırlatıcı HTTP akışları."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import ReminderForm, SnoozeForm
from .models import Reminder, ReminderOccurrence
from .selectors import get_user_reminder, get_user_reminders
from .services import (
    MAX_REMINDERS_PER_USER,
    REMINDER_LIMIT_MESSAGE,
    NoPendingOccurrence,
    ReminderLimitReached,
    create_reminder,
    record_occurrence_action,
    update_reminder,
)

@login_required
def reminder_list(request: HttpRequest) -> HttpResponse:
    selected_status = request.GET.get("status", "all")
    status_filter = (
        selected_status if selected_status in Reminder.Status.values else None
    )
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


@login_required
@require_POST
def reminder_done(request: HttpRequest, reminder_id: int) -> HttpResponse:
    reminder = get_user_reminder(request.user, reminder_id)
    try:
        record_occurrence_action(
            reminder,
            ReminderOccurrence.Status.DONE,
            occurrence_id=request.POST.get("occurrence_id"),
        )
    except NoPendingOccurrence:
        messages.info(request, "Bu hatırlatıcının işlenecek bir tekrarı yok.")
    else:
        messages.success(request, "Yaptım olarak kaydedildi.")
    return redirect("core:dashboard")


@login_required
@require_POST
def reminder_not_done(request: HttpRequest, reminder_id: int) -> HttpResponse:
    reminder = get_user_reminder(request.user, reminder_id)
    try:
        record_occurrence_action(
            reminder,
            ReminderOccurrence.Status.NOT_DONE,
            occurrence_id=request.POST.get("occurrence_id"),
        )
    except NoPendingOccurrence:
        messages.info(request, "Bu hatırlatıcının işlenecek bir tekrarı yok.")
    else:
        messages.success(request, "Yapılmadı olarak kaydedildi.")
    return redirect("core:dashboard")


@login_required
@require_http_methods(["GET", "POST"])
def reminder_snooze(request: HttpRequest, reminder_id: int) -> HttpResponse:
    reminder = get_user_reminder(request.user, reminder_id)
    pending_occurrence = reminder.occurrences.filter(
        status=ReminderOccurrence.Status.PENDING
    ).order_by("-created_at", "-pk").first()
    if pending_occurrence is None:
        messages.info(request, "Bu hatırlatıcının ertelenecek bir tekrarı yok.")
        return redirect("reminders:list")

    form = SnoozeForm(request.POST or None, reminder=reminder)
    if request.method == "POST" and form.is_valid():
        try:
            record_occurrence_action(
                reminder,
                ReminderOccurrence.Status.SNOOZED,
                occurrence_id=request.POST.get("occurrence_id"),
                snooze_until=form.cleaned_data["snooze_until"],
            )
        except NoPendingOccurrence:
            messages.info(request, "Bu hatırlatıcının ertelenecek bir tekrarı yok.")
        else:
            messages.success(request, "Hatırlatıcın ertelendi.")
        return redirect("reminders:list")

    return render(
        request,
        "reminders/snooze.html",
        {"form": form, "reminder": reminder, "occurrence": pending_occurrence},
        status=400 if request.method == "POST" else 200,
    )


@login_required
def reminder_history(request: HttpRequest, reminder_id: int) -> HttpResponse:
    reminder = get_user_reminder(request.user, reminder_id)
    occurrences = reminder.occurrences.order_by("-scheduled_at", "-created_at")
    page_obj = Paginator(occurrences, 20).get_page(request.GET.get("page"))
    return render(
        request,
        "reminders/history.html",
        {"reminder": reminder, "page_obj": page_obj},
    )


@login_required
def notification_settings(request: HttpRequest) -> HttpResponse:
    return render(request, "reminders/notification_settings.html")


@csrf_exempt
@require_POST
def dispatch_reminders(request: HttpRequest) -> JsonResponse:
    return JsonResponse(
        {"error": "Web Push bildirimleri devre dışı."},
        status=410,
    )


@require_GET
def service_worker(request: HttpRequest) -> HttpResponse:
    worker_path = settings.BASE_DIR / "static" / "service-worker.js"
    response = HttpResponse(
        worker_path.read_text(encoding="utf-8"),
        content_type="application/javascript; charset=utf-8",
    )
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response
