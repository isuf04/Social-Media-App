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


class ProfileEndpointTests(APITestCase):
    """Covers GET/PATCH /api/users/me/, GET /api/users/{id}/ and the list."""

    USERS_URL = "/api/users/"
    ME_URL = "/api/users/me/"

    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.access = str(RefreshToken.for_user(self.user).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_own_profile_returns_bio_and_zero_counts(self):
        response = self.client.get(self.ME_URL, **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "yusuf")
        self.assertEqual(response.data["bio"], "")
        self.assertIsNone(response.data["avatar_url"])
        self.assertEqual(response.data["followers_count"], 0)
        self.assertEqual(response.data["following_count"], 0)
        self.assertEqual(response.data["posts_count"], 0)
        self.assertTrue(response.data["is_self"])
        self.assertNotIn("password", response.data)

    def test_bio_update_persists(self):
        response = self.client.patch(
            self.ME_URL, {"bio": "Building MiniSocial"}, format="json", **self.auth_headers
        )
        self.user.profile.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["bio"], "Building MiniSocial")
        self.assertEqual(self.user.profile.bio, "Building MiniSocial")

    def test_bio_over_500_characters_is_rejected(self):
        response = self.client.patch(
            self.ME_URL, {"bio": "x" * 501}, format="json", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("bio", response.data)

    def test_avatar_with_disallowed_content_type_is_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        # Text bytes renamed to avatar.png must fail the magic-byte check,
        # whatever the declared content type claims.
        avatar = SimpleUploadedFile(
            "avatar.png", b"definitely not an image", content_type="image/png"
        )

        response = self.client.patch(
            self.ME_URL, {"avatar": avatar}, format="multipart", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("avatar", response.data)

    def test_profile_update_requires_authentication(self):
        response = self.client.patch(self.ME_URL, {"bio": "nope"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_list_contains_all_users(self):
        response = self.client.get(self.USERS_URL, **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        usernames = [row["username"] for row in response.data["results"]]
        self.assertIn("yusuf", usernames)
        self.assertIn("ayesha", usernames)

    def test_other_user_profile_is_marked_not_self(self):
        response = self.client.get(
            f"{self.USERS_URL}{self.other_user.id}/", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "ayesha")
        self.assertFalse(response.data["is_self"])

    def test_unknown_user_returns_404(self):
        response = self.client.get(f"{self.USERS_URL}99999/", **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ProfileCountsTests(APITestCase):
    """Counts must come from real follow and post rows, never stored values."""

    ME_URL = "/api/users/me/"
    USERS_URL = "/api/users/"

    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.access = str(RefreshToken.for_user(self.user).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_follower_and_following_counts_reflect_follow_rows(self):
        from follows.models import Follow

        Follow.objects.create(follower=self.other_user, followed=self.user)

        own_response = self.client.get(self.ME_URL, **self.auth_headers)
        other_response = self.client.get(
            f"{self.USERS_URL}{self.other_user.id}/", **self.auth_headers
        )

        self.assertEqual(own_response.data["followers_count"], 1)
        self.assertEqual(own_response.data["following_count"], 0)
        self.assertEqual(other_response.data["followers_count"], 0)
        self.assertEqual(other_response.data["following_count"], 1)

    def test_posts_count_reflects_post_rows(self):
        from posts.models import Post

        Post.objects.create(author=self.user, caption="First post!")
        Post.objects.create(author=self.other_user, caption="Hello")

        response = self.client.get(self.ME_URL, **self.auth_headers)

        self.assertEqual(response.data["posts_count"], 1)


class UserSearchTests(APITestCase):
    """Covers GET /api/users/search/?q=term."""

    SEARCH_URL = "/api/users/search/"

    def setUp(self):
        User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        User.objects.create_user(
            username="yusufali", email="yusufali@example.com", password="StrongPass456!"
        )
        User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass789!"
        )
        self.user = User.objects.get(username="ayesha")
        self.access = str(RefreshToken.for_user(self.user).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_search_matches_partial_usernames_case_insensitively(self):
        response = self.client.get(
            self.SEARCH_URL, {"q": "YUS"}, **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        usernames = sorted(row["username"] for row in response.data["results"])
        self.assertEqual(usernames, ["yusuf", "yusufali"])

    def test_search_without_query_returns_all_users(self):
        response = self.client.get(self.SEARCH_URL, **self.auth_headers)

        usernames = sorted(row["username"] for row in response.data["results"])
        self.assertEqual(usernames, ["ayesha", "yusuf", "yusufali"])

    def test_search_without_match_returns_empty_results(self):
        response = self.client.get(self.SEARCH_URL, {"q": "zzz"}, **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], [])

    def test_search_requires_authentication(self):
        response = self.client.get(self.SEARCH_URL, {"q": "yus"})

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class PayloadPrivacyTests(APITestCase):
    """User-listing endpoints must never expose emails or password hashes."""

    def setUp(self):
        User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.viewer = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.access = str(RefreshToken.for_user(self.viewer).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_search_results_only_expose_public_fields(self):
        response = self.client.get(
            "/api/users/search/?q=yus", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for row in response.data["results"]:
            self.assertEqual(
                sorted(row.keys()), ["avatar_url", "id", "is_online", "username"]
            )

    def test_user_list_only_exposes_public_fields(self):
        response = self.client.get("/api/users/", **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for row in response.data["results"]:
            self.assertEqual(
                sorted(row.keys()), ["avatar_url", "id", "is_online", "username"]
            )
