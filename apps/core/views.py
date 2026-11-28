"""Tanıtım sayfası için temel görünüm."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.reminders.selectors import get_upcoming_reminders, get_user_reminders


def home(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    return render(request, "core/home.html")


@login_required
def dashboard(request):
    return render(
        request,
        "core/dashboard.html",
        {
            "reminders": get_upcoming_reminders(request.user),
            "reminder_count": get_user_reminders(request.user).count(),
        },
    )
