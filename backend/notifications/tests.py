"""Automated tests for the notifications API and its creation rules."""

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from follows.models import Follow
from posts.models import Comment, Post

from .models import Notification

User = get_user_model()

NOTIFICATIONS_URL = "/api/notifications/"


class NotificationCreationTests(APITestCase):
    """Likes, comments and follows must all produce their notifications."""

    def setUp(self):
        self.owner = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.actor = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.post = Post.objects.create(author=self.owner, caption="Notify me")
        self.access = str(RefreshToken.for_user(self.actor).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_like_creates_notification_for_post_author(self):
        self.client.post(f"/api/posts/{self.post.id}/like/", **self.auth_headers)

        notification = Notification.objects.get()
        self.assertEqual(notification.recipient, self.owner)
        self.assertEqual(notification.actor, self.actor)
        self.assertEqual(notification.verb, "like")
        self.assertEqual(notification.post, self.post)

    def test_liking_own_post_creates_no_notification(self):
        owner_access = str(RefreshToken.for_user(self.owner).access_token)
        owner_headers = {"HTTP_AUTHORIZATION": f"Bearer {owner_access}"}
        self.client.post(f"/api/posts/{self.post.id}/like/", **owner_headers)

        self.assertEqual(Notification.objects.count(), 0)

    def test_unlike_removes_notification(self):
        self.client.post(f"/api/posts/{self.post.id}/like/", **self.auth_headers)
        self.client.delete(f"/api/posts/{self.post.id}/like/", **self.auth_headers)

        self.assertEqual(Notification.objects.count(), 0)

    def test_comment_creates_notification_and_deletion_removes_it(self):
        comments_url = f"/api/posts/{self.post.id}/comments/"
        created = self.client.post(
            comments_url, {"content": "Nice!"}, format="json", **self.auth_headers
        )

        self.assertEqual(Notification.objects.filter(verb="comment").count(), 1)

        self.client.delete(
            f"/api/comments/{created.data['id']}/", **self.auth_headers
        )
        self.assertEqual(Notification.objects.filter(verb="comment").count(), 0)

    def test_commenting_on_own_post_creates_no_notification(self):
        owner_access = str(RefreshToken.for_user(self.owner).access_token)
        owner_headers = {"HTTP_AUTHORIZATION": f"Bearer {owner_access}"}
        self.client.post(
            f"/api/posts/{self.post.id}/comments/",
            {"content": "Self talk"},
            format="json",
            **owner_headers,
        )

        self.assertEqual(Notification.objects.count(), 0)

    def test_follow_creates_notification_and_unfollow_removes_it(self):
        self.client.post(
            f"/api/users/{self.owner.id}/follow/", **self.auth_headers
        )
        self.assertEqual(Notification.objects.filter(verb="follow").count(), 1)

        self.client.delete(
            f"/api/users/{self.owner.id}/follow/", **self.auth_headers
        )
        self.assertEqual(Notification.objects.filter(verb="follow").count(), 0)

    def test_duplicate_events_do_not_pile_up_rows(self):
        like_url = f"/api/posts/{self.post.id}/like/"
        self.client.post(like_url, **self.auth_headers)
        self.client.delete(like_url, **self.auth_headers)
        self.client.post(like_url, **self.auth_headers)

        follow_url = f"/api/users/{self.owner.id}/follow/"
        self.client.post(follow_url, **self.auth_headers)
        self.client.delete(follow_url, **self.auth_headers)
        self.client.post(follow_url, **self.auth_headers)

        self.assertEqual(Notification.objects.filter(verb="like").count(), 1)
        self.assertEqual(Notification.objects.filter(verb="follow").count(), 1)


class NotificationEndpointTests(APITestCase):
    """Covers listing, privacy and marking notifications as read."""

    def setUp(self):
        self.recipient = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.actor = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.post = Post.objects.create(author=self.actor, caption="Their post")
        Notification.objects.create(
            recipient=self.recipient, actor=self.actor, verb="like", post=self.post
        )
        Notification.objects.create(
            recipient=self.actor, actor=self.recipient, verb="follow"
        )
        self.access = str(RefreshToken.for_user(self.recipient).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_list_returns_only_own_notifications(self):
        response = self.client.get(NOTIFICATIONS_URL, **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["verb"], "like")
        self.assertEqual(results[0]["actor"]["username"], "ayesha")
        self.assertEqual(results[0]["post"]["id"], self.post.id)

    def test_mark_read_updates_state(self):
        notification = Notification.objects.get(
            recipient=self.recipient, verb="like"
        )

        response = self.client.patch(
            f"{NOTIFICATIONS_URL}{notification.id}/read/", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)
        self.assertTrue(response.data["is_read"])

    def test_foreign_notification_is_not_reachable(self):
        foreign = Notification.objects.get(recipient=self.actor)

        response = self.client.patch(
            f"{NOTIFICATIONS_URL}{foreign.id}/read/", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        foreign.refresh_from_db()
        self.assertFalse(foreign.is_read)

    def test_list_requires_authentication(self):
        response = self.client.get(NOTIFICATIONS_URL)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
