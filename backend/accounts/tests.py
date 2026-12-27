"""Automated tests for the authentication API."""

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

REGISTER_URL = "/api/auth/register/"
LOGIN_URL = "/api/auth/login/"
LOGOUT_URL = "/api/auth/logout/"
REFRESH_URL = "/api/auth/token/refresh/"
ME_URL = "/api/auth/me/"

VALID_PAYLOAD = {
    "username": "yusuf",
    "email": "yusuf@example.com",
    "password": "StrongPass123!",
    "first_name": "Yusuf",
    "last_name": "Ali",
}


class RegistrationTests(APITestCase):
    def test_registration_creates_user_and_returns_tokens(self):
        response = self.client.post(REGISTER_URL, VALID_PAYLOAD, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="yusuf").exists())
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["username"], "yusuf")
        # The password hash must never appear in any response.
        self.assertNotIn("password", response.data["user"])

    def test_registration_creates_profile_row(self):
        self.client.post(REGISTER_URL, VALID_PAYLOAD, format="json")

        user = User.objects.get(username="yusuf")
        self.assertIsNotNone(user.profile)

    def test_duplicate_username_is_rejected(self):
        self.client.post(REGISTER_URL, VALID_PAYLOAD, format="json")

        duplicate = {**VALID_PAYLOAD, "email": "other@example.com"}
        response = self.client.post(REGISTER_URL, duplicate, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)
        self.assertEqual(User.objects.count(), 1)

    def test_duplicate_email_is_rejected(self):
        self.client.post(REGISTER_URL, VALID_PAYLOAD, format="json")

        duplicate = {**VALID_PAYLOAD, "username": "other_user"}
        response = self.client.post(REGISTER_URL, duplicate, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_weak_password_is_rejected(self):
        payload = {**VALID_PAYLOAD, "password": "123"}
        response = self.client.post(REGISTER_URL, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)
        self.assertFalse(User.objects.exists())

    def test_password_similarity_to_username_is_rejected(self):
        payload = {**VALID_PAYLOAD, "username": "yusufali", "password": "yusufali123!"}
        response = self.client.post(REGISTER_URL, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_is_stored_hashed(self):
        self.client.post(REGISTER_URL, VALID_PAYLOAD, format="json")

        user = User.objects.get(username="yusuf")
        self.assertNotEqual(user.password, VALID_PAYLOAD["password"])
        self.assertTrue(user.password.startswith("pbkdf2_"))


class LoginTests(APITestCase):
    def setUp(self):
        self.credentials = {"username": "yusuf", "password": "StrongPass123!"}
        User.objects.create_user(
            username=self.credentials["username"],
            email="yusuf@example.com",
            password=self.credentials["password"],
        )

    def test_login_returns_tokens(self):
        response = self.client.post(LOGIN_URL, self.credentials, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["username"], "yusuf")

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(
            LOGIN_URL, {"username": "yusuf", "password": "WrongPass123!"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AuthenticatedUserTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.access = str(RefreshToken.for_user(self.user).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_me_returns_current_user(self):
        response = self.client.get(ME_URL, **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "yusuf")
        self.assertEqual(response.data["email"], "yusuf@example.com")
        self.assertNotIn("password", response.data)

    def test_me_without_token_is_forbidden(self):
        response = self.client.get(ME_URL)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class TokenLifecycleTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )

    def login(self):
        return self.client.post(
            LOGIN_URL,
            {"username": "yusuf", "password": "StrongPass123!"},
            format="json",
        ).data

    def test_refresh_returns_new_access_token(self):
        tokens = self.login()

        response = self.client.post(
            REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_logout_blacklists_refresh_token(self):
        tokens = self.login()

        auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {tokens['access']}"}
        logout_response = self.client.post(
            LOGOUT_URL, {"refresh": tokens["refresh"]}, format="json", **auth_headers
        )
        refresh_response = self.client.post(
            REFRESH_URL, {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            refresh_response.status_code, status.HTTP_401_UNAUTHORIZED
        )

    def test_logout_requires_authentication(self):
        tokens = self.login()

        response = self.client.post(
            LOGOUT_URL, {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_without_refresh_token_is_rejected(self):
        tokens = self.login()

        auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {tokens['access']}"}
        response = self.client.post(LOGOUT_URL, {}, format="json", **auth_headers)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
