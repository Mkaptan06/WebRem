"""Hesap oluşturma, oturum açma ve erişim testleri."""
from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.services import LOGIN_ATTEMPT_LIMIT, REGISTER_ATTEMPT_LIMIT


class AccountFlowTests(TestCase):
    def test_registration_creates_hashed_password_and_logs_user_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "ayse",
                "password1": "StrongPass!923",
                "password2": "StrongPass!923",
            },
            follow=True,
        )

        self.assertRedirects(response, reverse("core:dashboard"))
        user = User.objects.get(username="ayse")
        self.assertTrue(user.check_password("StrongPass!923"))
        self.assertNotEqual(user.password, "StrongPass!923")
        self.assertEqual(int(self.client.session[SESSION_KEY]), user.pk)
        self.assertContains(response, "Hesabın oluşturuldu")

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "ayse",
                "password1": "StrongPass!923",
                "password2": "AnotherPass!456",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Girdiğin şifreler eşleşmiyor.")
        self.assertFalse(User.objects.filter(username="ayse").exists())

    def test_registration_rejects_duplicate_username(self):
        User.objects.create_user(username="ayse", password="ExistingPass!923")

        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "ayse",
                "password1": "StrongPass!923",
                "password2": "StrongPass!923",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu kullanıcı adı zaten kullanılıyor.")
        self.assertEqual(User.objects.filter(username="ayse").count(), 1)

    def test_login_accepts_valid_credentials(self):
        User.objects.create_user(username="ayse", password="StrongPass!923")

        response = self.client.post(
            reverse("accounts:login"),
            {"username": "ayse", "password": "StrongPass!923"},
            follow=True,
        )

        self.assertRedirects(response, reverse("core:dashboard"))
        self.assertContains(response, "Merhaba, ayse.")

    def test_login_uses_generic_error_for_invalid_credentials(self):
        User.objects.create_user(username="ayse", password="StrongPass!923")

        response = self.client.post(
            reverse("accounts:login"),
            {"username": "ayse", "password": "WrongPass!923"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kullanıcı adı veya şifre hatalı.")
        self.assertEqual(response.context["form"].errors.keys(), {"__all__"})

    def test_logout_is_post_only_and_ends_session(self):
        user = User.objects.create_user(username="ayse", password="StrongPass!923")
        self.client.force_login(user)

        get_response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(get_response.status_code, 405)
        self.assertEqual(int(self.client.session[SESSION_KEY]), user.pk)

        post_response = self.client.post(reverse("accounts:logout"), follow=True)
        self.assertRedirects(post_response, reverse("core:home"))
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertContains(post_response, "Güvenli bir şekilde çıkış yaptın.")

    def test_dashboard_requires_authentication(self):
        response = self.client.get(reverse("core:dashboard"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('core:dashboard')}",
        )

    def test_authenticated_home_redirects_to_dashboard(self):
        user = User.objects.create_user(username="ayse", password="StrongPass!923")
        self.client.force_login(user)

        response = self.client.get(reverse("core:home"))

        self.assertRedirects(response, reverse("core:dashboard"))

    def test_login_form_enforces_csrf(self):
        client = Client(enforce_csrf_checks=True)
        response = client.get(reverse("accounts:login"))

        self.assertContains(response, "csrfmiddlewaretoken")
        rejected_post = client.post(
            reverse("accounts:login"),
            {"username": "ayse", "password": "StrongPass!923"},
        )
        self.assertEqual(rejected_post.status_code, 403)

    def test_login_endpoint_limits_repeated_attempts(self):
        for _ in range(LOGIN_ATTEMPT_LIMIT):
            response = self.client.post(
                reverse("accounts:login"),
                {"username": "ayse", "password": "WrongPass!923"},
            )
            self.assertEqual(response.status_code, 200)

        limited_response = self.client.post(
            reverse("accounts:login"),
            {"username": "ayse", "password": "WrongPass!923"},
        )

        self.assertEqual(limited_response.status_code, 429)
        self.assertContains(limited_response, "Çok sayıda deneme", status_code=429)

    def test_registration_endpoint_limits_repeated_attempts(self):
        invalid_data = {"username": "ayse", "password1": "", "password2": ""}
        for _ in range(REGISTER_ATTEMPT_LIMIT):
            response = self.client.post(reverse("accounts:register"), invalid_data)
            self.assertEqual(response.status_code, 200)

        limited_response = self.client.post(
            reverse("accounts:register"), invalid_data
        )

        self.assertEqual(limited_response.status_code, 429)
        self.assertContains(limited_response, "Çok sayıda deneme", status_code=429)
