"""Hatırlatıcı HTTP akışları."""
import hashlib
import json
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import ReminderForm, SnoozeForm
from .models import (
    NotificationDelivery,
    PushSubscription,
    Reminder,
    ReminderOccurrence,
)
from .notifications import WebPushProvider, dispatch_due_notifications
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

PUSH_ENDPOINT_DOMAINS = (
    "fcm.googleapis.com",
    "push.services.mozilla.com",
    "push.apple.com",
    "notify.windows.com",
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
    return render(
        request,
        "reminders/notification_settings.html",
        {
            "push_configured": settings.WEB_PUSH_CONFIGURED,
            "vapid_public_key": settings.VAPID_PUBLIC_KEY,
            "active_subscription_count": request.user.push_subscriptions.filter(
                is_active=True
            ).count(),
        },
    )


def _json_body(request):
    if len(request.body) > 8192:
        return None
    try:
        data = json.loads(request.body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _valid_push_endpoint(endpoint):
    if (
        not isinstance(endpoint, str)
        or len(endpoint) > 2048
        or any(character.isspace() for character in endpoint)
    ):
        return False
    try:
        parsed = urlsplit(endpoint)
        hostname = (parsed.hostname or "").lower().rstrip(".")
        parsed.port  # Accessing the port validates its syntax and range.
    except ValueError:
        return False
    return bool(
        parsed.scheme == "https"
        and hostname
        and parsed.netloc
        and parsed.username is None
        and parsed.password is None
        and not parsed.fragment
        and any(
            hostname == domain or hostname.endswith(f".{domain}")
            for domain in PUSH_ENDPOINT_DOMAINS
        )
    )


def _valid_push_key(value):
    return (
        isinstance(value, str)
        and 8 <= len(value) <= 256
        and re.fullmatch(r"[A-Za-z0-9_-]+", value) is not None
    )


def _deactivate_subscription(subscription, *, now=None):
    now = now or timezone.now()
    subscription.is_active = False
    subscription.updated_at = now
    subscription.save(update_fields=("is_active", "updated_at"))
    subscription.deliveries.filter(
        status__in=(
            NotificationDelivery.Status.QUEUED,
            NotificationDelivery.Status.PROCESSING,
        )
    ).update(
        status=NotificationDelivery.Status.CANCELLED,
        updated_at=now,
    )


@login_required
@require_POST
def push_subscribe(request: HttpRequest) -> JsonResponse:
    if not settings.WEB_PUSH_CONFIGURED:
        return JsonResponse(
            {"error": "Push bildirimleri sunucuda yapılandırılmamış."},
            status=503,
        )
    data = _json_body(request)
    keys = data.get("keys") if data else None
    endpoint = data.get("endpoint") if data else None
    if not _valid_push_endpoint(endpoint) or not isinstance(keys, dict) or not all(
        _valid_push_key(keys.get(key)) for key in ("p256dh", "auth")
    ):
        return JsonResponse({"error": "Geçersiz tarayıcı aboneliği."}, status=400)

    endpoint_hash = hashlib.sha256(endpoint.encode("utf-8")).hexdigest()
    PushSubscription.objects.update_or_create(
        endpoint_hash=endpoint_hash,
        defaults={
            "user": request.user,
            "endpoint": endpoint,
            "keys": {"p256dh": keys["p256dh"], "auth": keys["auth"]},
            "user_agent": request.META.get("HTTP_USER_AGENT", "")[:255],
            "is_active": True,
            "updated_at": timezone.now(),
        },
    )
    return JsonResponse({"status": "subscribed"})


@login_required
@require_POST
def push_unsubscribe(request: HttpRequest) -> JsonResponse:
    data = _json_body(request)
    endpoint = data.get("endpoint") if data else None
    if not _valid_push_endpoint(endpoint):
        return JsonResponse({"error": "Geçersiz tarayıcı aboneliği."}, status=400)
    endpoint_hash = hashlib.sha256(endpoint.encode("utf-8")).hexdigest()
    subscription = PushSubscription.objects.filter(
        user=request.user,
        endpoint_hash=endpoint_hash,
        is_active=True,
    ).first()
    if subscription:
        _deactivate_subscription(subscription)
    return JsonResponse({"status": "unsubscribed"})


@login_required
@require_POST
def push_test(request: HttpRequest) -> JsonResponse:
    if not settings.WEB_PUSH_CONFIGURED:
        return JsonResponse(
            {"error": "Push bildirimleri sunucuda yapılandırılmamış."},
            status=503,
        )
    subscription = request.user.push_subscriptions.filter(
        is_active=True
    ).order_by("-updated_at").first()
    if subscription is None:
        return JsonResponse({"error": "Etkin tarayıcı aboneliği bulunamadı."}, status=404)
    try:
        WebPushProvider().send(
            subscription,
            {
                "title": "Webrem test bildirimi",
                "body": "Tarayıcı bildirimleri çalışıyor.",
                "tag": "webrem-test",
                "url": "/settings/",
            },
        )
    except Exception as exception:
        response = getattr(exception, "response", None)
        status_code = getattr(response, "status_code", None)
        if status_code in (404, 410):
            _deactivate_subscription(subscription)
        return JsonResponse(
            {"error": "Test bildirimi gönderilemedi. Aboneliği yenileyip tekrar dene."},
            status=502,
        )
    return JsonResponse({"status": "sent"})


@csrf_exempt
@require_POST
def dispatch_reminders(request: HttpRequest) -> JsonResponse:
    expected_secret = settings.CRON_SECRET
    if len(expected_secret) < 32:
        return JsonResponse({"error": "Cron secret yapılandırılmamış."}, status=503)
    authorization = request.headers.get("Authorization", "")
    provided_secret = (
        authorization.removeprefix("Bearer ").strip()
        if authorization.startswith("Bearer ")
        else ""
    )
    if not constant_time_compare(provided_secret, expected_secret):
        return JsonResponse({"error": "Yetkisiz."}, status=401)
    if not settings.WEB_PUSH_CONFIGURED:
        return JsonResponse({"error": "Push bildirimleri yapılandırılmamış."}, status=503)
    result = dispatch_due_notifications()
    return JsonResponse(result)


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
