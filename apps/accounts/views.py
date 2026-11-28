"""Kullanıcı hesap işlemleri."""
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST, require_http_methods

from .forms import LoginForm, RegisterForm
from .services import (
    LOGIN_ATTEMPT_LIMIT,
    LOGIN_ATTEMPT_WINDOW,
    REGISTER_ATTEMPT_LIMIT,
    REGISTER_ATTEMPT_WINDOW,
    is_rate_limited,
)


class AccountLoginView(LoginView):
    authentication_form = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST" and is_rate_limited(
            "login",
            f"{request.META.get('REMOTE_ADDR', 'unknown')}:{request.POST.get('username', '').casefold()}",
            limit=LOGIN_ATTEMPT_LIMIT,
            window=LOGIN_ATTEMPT_WINDOW,
        ):
            return render(
                request,
                "accounts/rate_limited.html",
                status=429,
                context={"retry_minutes": LOGIN_ATTEMPT_WINDOW.seconds // 60},
            )
        return super().dispatch(request, *args, **kwargs)


@require_http_methods(["GET", "POST"])
def register(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("core:dashboard")

    if request.method == "POST" and is_rate_limited(
        "register",
        request.META.get("REMOTE_ADDR", "unknown"),
        limit=REGISTER_ATTEMPT_LIMIT,
        window=REGISTER_ATTEMPT_WINDOW,
    ):
        return render(
            request,
            "accounts/rate_limited.html",
            status=429,
            context={"retry_minutes": REGISTER_ATTEMPT_WINDOW.seconds // 60},
        )

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Hesabın oluşturuldu. Hoş geldin!")
        return redirect("core:dashboard")

    return render(request, "accounts/register.html", {"form": form})


@login_required
@require_POST
def account_logout(request: HttpRequest) -> HttpResponse:
    logout(request)
    messages.success(request, "Güvenli bir şekilde çıkış yaptın.")
    return redirect("core:home")
