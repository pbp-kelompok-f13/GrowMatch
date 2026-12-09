from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Profile

User = get_user_model()


class AccountsAPITests(APITestCase):
    def setUp(self):
        self.register_url = reverse("accounts:api_register")
        self.login_url = reverse("accounts:api_login")
        self.logout_url = reverse("accounts:api_logout")
        self.me_url = reverse("accounts:api_me")

    def create_user_and_authenticate(self, username="testuser", password="StrongPass!2026"):
        user = User.objects.create_user(
            username=username,
            password=password,
            email="test@example.com",
        )
        Profile.objects.get_or_create(user=user)
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        return user, token

    def test_register_success(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "newuser",
                "password1": "StrongPass!2026",
                "password2": "StrongPass!2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "success")
        self.assertTrue(User.objects.filter(username="newuser").exists())
        self.assertTrue(
            Profile.objects.filter(user__username="newuser").exists()
        )

    def test_register_failure(self):
        response = self.client.post(
            self.register_url,
            {
                "username": "newuser",
                "password1": "weak",
                "password2": "different",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["status"], "error")
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_login_success(self):
        User.objects.create_user(
            username="loginuser",
            password="StrongPass!2026",
        )

        response = self.client.post(
            self.login_url,
            {
                "username": "loginuser",
                "password": "StrongPass!2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")
        self.assertEqual(response.data["username"], "loginuser")
        self.assertIn("token", response.data)

    def test_login_failure(self):
        User.objects.create_user(
            username="loginuser",
            password="StrongPass!2026",
        )

        response = self.client.post(
            self.login_url,
            {
                "username": "loginuser",
                "password": "wrong-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["status"], "error")

    def test_logout_success(self):
        user, token = self.create_user_and_authenticate()

        response = self.client.post(self.logout_url, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "success")
        self.assertFalse(Token.objects.filter(user=user).exists())

    def test_me_without_login_is_rejected(self):
        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_get_profile(self):
        user, _ = self.create_user_and_authenticate()
        profile = user.profile
        profile.location = "Depok"
        profile.bio = "Urban farming beginner"
        profile.save()

        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], user.username)
        self.assertEqual(response.data["location"], "Depok")
        self.assertEqual(response.data["bio"], "Urban farming beginner")

    def test_me_patch_profile(self):
        user, _ = self.create_user_and_authenticate()

        response = self.client.patch(
            self.me_url,
            {
                "username": "updateduser",
                "email": "updated@example.com",
                "location": "Jakarta",
                "bio": "I love growing plants",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        user.profile.refresh_from_db()
        self.assertEqual(user.username, "updateduser")
        self.assertEqual(user.email, "updated@example.com")
        self.assertEqual(user.profile.location, "Jakarta")
        self.assertEqual(user.profile.bio, "I love growing plants")


class StaffFlagTests(APITestCase):
    """The mobile app reads is_staff to decide whether to show catalog admin actions."""

    def test_login_reports_staff_flag(self):
        User.objects.create_user(username="boss", password="StrongPass!2026", is_staff=True)
        User.objects.create_user(username="grower", password="StrongPass!2026")
        url = reverse("accounts:api_login")

        staff = self.client.post(url, {"username": "boss", "password": "StrongPass!2026"}, format="json")
        regular = self.client.post(url, {"username": "grower", "password": "StrongPass!2026"}, format="json")

        self.assertIs(staff.data["is_staff"], True)
        self.assertIs(regular.data["is_staff"], False)

    def test_profile_reports_staff_flag_and_ignores_writes_to_it(self):
        user = User.objects.create_user(username="grower", password="StrongPass!2026")
        Profile.objects.get_or_create(user=user)
        self.client.force_authenticate(user)
        url = reverse("accounts:api_me")

        self.assertIs(self.client.get(url).data["is_staff"], False)

        self.client.patch(url, {"is_staff": True, "bio": "Hello"}, format="json")
        user.refresh_from_db()

        self.assertFalse(user.is_staff)
