"""Kayıt ve giriş formları."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.forms import UsernameField
from django.contrib.auth.models import User


class RegisterForm(UserCreationForm):
    username = UsernameField(
        label="Kullanıcı adı",
        help_text="",
        error_messages={"unique": "Bu kullanıcı adı zaten kullanılıyor."},
        widget=forms.TextInput(
            attrs={"autocomplete": "username", "autofocus": True}
        ),
    )
    password1 = forms.CharField(
        label="Şifre",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="En az 8 karakter kullan ve kolay tahmin edilebilir bir şifre seçme.",
    )
    password2 = forms.CharField(
        label="Şifre tekrarı",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="",
    )

    error_messages = {
        "password_mismatch": "Girdiğin şifreler eşleşmiyor.",
    }

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)


class LoginForm(AuthenticationForm):
    username = UsernameField(
        label="Kullanıcı adı",
        widget=forms.TextInput(
            attrs={"autofocus": True, "autocomplete": "username"}
        ),
    )
    password = forms.CharField(
        label="Şifre",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    error_messages = {
        "invalid_login": "Kullanıcı adı veya şifre hatalı.",
        "inactive": "Bu hesap şu anda kullanılamıyor.",
    }
