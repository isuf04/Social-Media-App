"""Automated tests for the follow system API."""

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Follow

User = get_user_model()


class FollowEndpointTests(APITestCase):
    """Covers follow/unfollow/status and the follower/following lists."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.third_user = User.objects.create_user(
            username="zainab", email="zainab@example.com", password="StrongPass789!"
        )
        self.access = str(RefreshToken.for_user(self.user).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def follow_url(self, user_id):
        return f"/api/users/{user_id}/follow/"

    def test_follow_then_duplicate_follow(self):
        first = self.client.post(
            self.follow_url(self.other_user.id), **self.auth_headers
        )
        duplicate = self.client.post(
            self.follow_url(self.other_user.id), **self.auth_headers
        )

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(first.data["followers_count"], 1)
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Follow.objects.count(), 1)

    def test_self_follow_is_rejected(self):
        response = self.client.post(self.follow_url(self.user.id), **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Follow.objects.count(), 0)

    def test_follow_status_endpoint_and_profile_field(self):
        url = self.follow_url(self.other_user.id)

        before = self.client.get(url, **self.auth_headers)
        self.client.post(url, **self.auth_headers)
        after = self.client.get(url, **self.auth_headers)
        profile = self.client.get(
            f"/api/users/{self.other_user.id}/", **self.auth_headers
        )

        self.assertFalse(before.data["is_following"])
        self.assertTrue(after.data["is_following"])
        self.assertTrue(profile.data["is_following"])

    def test_unfollow_then_unfollow_again(self):
        self.client.post(self.follow_url(self.other_user.id), **self.auth_headers)

        removed = self.client.delete(
            self.follow_url(self.other_user.id), **self.auth_headers
        )
        missing = self.client.delete(
            self.follow_url(self.other_user.id), **self.auth_headers
        )

        self.assertEqual(removed.status_code, status.HTTP_200_OK)
        self.assertEqual(removed.data["followers_count"], 0)
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)

    def test_follow_unknown_user_returns_404(self):
        response = self.client.post(self.follow_url(99999), **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_followers_list_shows_who_follows_target(self):
        Follow.objects.create(follower=self.user, followed=self.other_user)
        Follow.objects.create(follower=self.third_user, followed=self.other_user)

        response = self.client.get(
            f"/api/users/{self.other_user.id}/followers/", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        usernames = [row["username"] for row in response.data["results"]]
        self.assertEqual(sorted(usernames), ["yusuf", "zainab"])

    def test_following_list_shows_who_target_follows(self):
        Follow.objects.create(follower=self.other_user, followed=self.user)
        Follow.objects.create(follower=self.other_user, followed=self.third_user)

        response = self.client.get(
            f"/api/users/{self.other_user.id}/following/", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        usernames = [row["username"] for row in response.data["results"]]
        self.assertEqual(sorted(usernames), ["yusuf", "zainab"])

    def test_followers_list_is_empty_without_follows(self):
        response = self.client.get(
            f"/api/users/{self.user.id}/followers/", **self.auth_headers
        )

        self.assertEqual(response.data["results"], [])

    def test_follow_endpoints_require_authentication(self):
        follow_attempt = self.client.post(self.follow_url(self.other_user.id))
        status_attempt = self.client.get(self.follow_url(self.other_user.id))
        list_attempt = self.client.get(
            f"/api/users/{self.other_user.id}/followers/"
        )

        self.assertEqual(follow_attempt.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(status_attempt.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(list_attempt.status_code, status.HTTP_401_UNAUTHORIZED)


class FollowDatabaseIntegrityTests(APITestCase):
    """Schema-level follow rules, tested straight through the ORM."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )

    def test_duplicate_follow_row_is_blocked_by_unique_constraint(self):
        from django.db import IntegrityError, transaction

        Follow.objects.create(follower=self.user, followed=self.other_user)

        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                Follow.objects.create(
                    follower=self.user, followed=self.other_user
                )

    def test_self_follow_row_is_blocked_by_check_constraint(self):
        from django.db import IntegrityError, transaction

        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                Follow.objects.create(follower=self.user, followed=self.user)

    def test_follow_requires_existing_users(self):
        from django.db import IntegrityError, transaction

        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                Follow.objects.create(
                    follower_id=self.user.id, followed_id=999999
                )
