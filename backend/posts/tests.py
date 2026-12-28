"""Automated tests for the user posts endpoint."""

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Post

User = get_user_model()


class UserPostsEndpointTests(APITestCase):
    """Covers GET /api/users/{id}/posts/."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.access = str(RefreshToken.for_user(self.user).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_posts_list_is_empty_for_user_without_posts(self):
        response = self.client.get(
            f"/api/users/{self.user.id}/posts/", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], [])

    def test_posts_list_returns_only_that_users_posts(self):
        Post.objects.create(author=self.user, caption="Mine")
        Post.objects.create(author=self.other_user, caption="Not mine")

        response = self.client.get(
            f"/api/users/{self.user.id}/posts/", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["caption"], "Mine")
        self.assertEqual(response.data["results"][0]["author"]["username"], "yusuf")

    def test_posts_list_requires_authentication(self):
        response = self.client.get(f"/api/users/{self.user.id}/posts/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
