"""Kayıt, giriş ve çıkış adresleri."""
from django.urls import path

from .views import AccountLoginView, account_logout, register


app_name = "accounts"
urlpatterns = [
    path("register/", register, name="register"),
    path("login/", AccountLoginView.as_view(), name="login"),
    path("logout/", account_logout, name="logout"),
]
