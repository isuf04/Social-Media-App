"""Automated tests for the post management API."""

import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Comment, Post, PostImage, PostLike

User = get_user_model()

POSTS_URL = "/api/posts/"


def make_png_bytes():
    """A real 1x1 PNG so DRF's ImageField validation accepts the file."""
    buffer = io.BytesIO()
    Image.new("RGB", (1, 1), color=(255, 0, 0)).save(buffer, format="PNG")
    return buffer.getvalue()


class PostCrudTests(APITestCase):
    """Covers create, list, detail, update and delete of posts."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.access = str(RefreshToken.for_user(self.user).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    # --- creation -------------------------------------------------------

    def test_create_post_with_caption(self):
        response = self.client.post(
            POSTS_URL, {"caption": "First post!"}, format="json", **self.auth_headers
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["caption"], "First post!")
        self.assertEqual(response.data["author"]["username"], "yusuf")
        self.assertIsNone(response.data["image_url"])
        self.assertTrue(Post.objects.filter(caption="First post!").exists())

    def test_post_is_linked_to_authenticated_user_not_payload(self):
        # A malicious payload tries to author the post as someone else.
        self.client.post(
            POSTS_URL,
            {"caption": "hijack", "author": self.other_user.id},
            format="json",
            **self.auth_headers,
        )

        post = Post.objects.get(caption="hijack")
        self.assertEqual(post.author, self.user)

    def test_empty_post_is_rejected(self):
        response = self.client.post(POSTS_URL, {}, format="json", **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_image_with_disallowed_content_type_is_rejected(self):
        # Text bytes renamed to photo.png: the magic-byte check must reject
        # the file even when the declared name and content type look like a
        # real image.
        fake = SimpleUploadedFile(
            "photo.png", b"definitely not an image", content_type="image/png"
        )

        response = self.client.post(
            POSTS_URL,
            {"images": [fake]},
            format="multipart",
            **self.auth_headers,
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("images", response.data)

    def test_create_requires_authentication(self):
        response = self.client.post(POSTS_URL, {"caption": "anon"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- listing and detail ---------------------------------------------

    def test_list_shows_all_users_posts_newest_first(self):
        older = Post.objects.create(author=self.user, caption="older")
        newer = Post.objects.create(author=self.other_user, caption="newer")

        response = self.client.get(POSTS_URL, **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        captions = [row["caption"] for row in response.data["results"]]
        self.assertIn("older", captions)
        self.assertIn("newer", captions)
        self.assertEqual(captions.index("newer"), 0)
        self.assertEqual(older.created_at <= newer.created_at, True)

    def test_detail_returns_post(self):
        post = Post.objects.create(author=self.user, caption="Hello")

        response = self.client.get(f"{POSTS_URL}{post.id}/", **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["caption"], "Hello")
        self.assertEqual(response.data["author"]["id"], self.user.id)

    def test_unknown_post_returns_404(self):
        response = self.client.get(f"{POSTS_URL}99999/", **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --- updates and ownership ------------------------------------------

    def test_owner_can_update_caption(self):
        post = Post.objects.create(author=self.user, caption="Before")

        response = self.client.patch(
            f"{POSTS_URL}{post.id}/",
            {"caption": "After"},
            format="json",
            **self.auth_headers,
        )
        post.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["caption"], "After")
        self.assertEqual(post.caption, "After")

    def test_non_owner_cannot_update_post(self):
        post = Post.objects.create(author=self.other_user, caption="Mine")

        response = self.client.patch(
            f"{POSTS_URL}{post.id}/",
            {"caption": "Hacked"},
            format="json",
            **self.auth_headers,
        )
        post.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(post.caption, "Mine")

    def test_non_owner_cannot_delete_post(self):
        post = Post.objects.create(author=self.other_user, caption="Mine")

        response = self.client.delete(f"{POSTS_URL}{post.id}/", **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Post.objects.filter(pk=post.pk).exists())

    def test_owner_can_delete_post_and_image_row_cascades(self):
        post = Post.objects.create(author=self.user, caption="Bye")
        PostImage.objects.create(post=post, public_id="minisocial/posts/demo")

        response = self.client.delete(f"{POSTS_URL}{post.id}/", **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Post.objects.filter(pk=post.pk).exists())
        self.assertEqual(PostImage.objects.count(), 0)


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


class LikeEndpointTests(APITestCase):
    """Covers POST/DELETE/GET /api/posts/{id}/like/."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.other_user = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.post = Post.objects.create(author=self.other_user, caption="Likable")
        self.access = str(RefreshToken.for_user(self.user).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}
        self.like_url = f"{POSTS_URL}{self.post.id}/like/"

    def test_like_and_duplicate_like(self):
        first = self.client.post(self.like_url, **self.auth_headers)
        duplicate = self.client.post(self.like_url, **self.auth_headers)

        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(first.data["like_count"], 1)
        self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unlike_and_unlike_again(self):
        self.client.post(self.like_url, **self.auth_headers)

        removed = self.client.delete(self.like_url, **self.auth_headers)
        missing = self.client.delete(self.like_url, **self.auth_headers)

        self.assertEqual(removed.status_code, status.HTTP_200_OK)
        self.assertEqual(removed.data["like_count"], 0)
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)

    def test_like_status_endpoint(self):
        absent = self.client.get(self.like_url, **self.auth_headers)
        self.client.post(self.like_url, **self.auth_headers)
        present = self.client.get(self.like_url, **self.auth_headers)

        self.assertEqual(absent.status_code, status.HTTP_200_OK)
        self.assertFalse(absent.data["liked_by_me"])
        self.assertTrue(present.data["liked_by_me"])

    def test_post_payload_reports_like_state(self):
        detail_url = f"{POSTS_URL}{self.post.id}/"

        before = self.client.get(detail_url, **self.auth_headers)
        self.client.post(self.like_url, **self.auth_headers)
        after = self.client.get(detail_url, **self.auth_headers)

        self.assertEqual(before.data["like_count"], 0)
        self.assertFalse(before.data["liked_by_me"])
        self.assertEqual(after.data["like_count"], 1)
        self.assertTrue(after.data["liked_by_me"])

    def test_like_unknown_post_returns_404(self):
        response = self.client.post(f"{POSTS_URL}99999/like/", **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CommentEndpointTests(APITestCase):
    """Covers comment create/list/update/delete and their permissions."""

    def setUp(self):
        self.post_owner = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.commenter = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.third_user = User.objects.create_user(
            username="zainab", email="zainab@example.com", password="StrongPass789!"
        )
        self.post = Post.objects.create(author=self.post_owner, caption="Talk here")

        self.commenter_access = str(
            RefreshToken.for_user(self.commenter).access_token
        )
        self.commenter_headers = {
            "HTTP_AUTHORIZATION": f"Bearer {self.commenter_access}"
        }
        self.post_owner_access = str(
            RefreshToken.for_user(self.post_owner).access_token
        )
        self.post_owner_headers = {
            "HTTP_AUTHORIZATION": f"Bearer {self.post_owner_access}"
        }
        self.third_access = str(RefreshToken.for_user(self.third_user).access_token)
        self.third_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.third_access}"}

        self.comments_url = f"{POSTS_URL}{self.post.id}/comments/"

    def test_create_and_list_comments(self):
        created = self.client.post(
            self.comments_url,
            {"content": "Nice post!"},
            format="json",
            **self.commenter_headers,
        )
        listed = self.client.get(self.comments_url, **self.commenter_headers)

        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["content"], "Nice post!")
        self.assertEqual(created.data["author"]["username"], "ayesha")
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listed.data["results"]), 1)
        self.assertEqual(listed.data["results"][0]["content"], "Nice post!")

    def test_comment_of_other_post_is_not_listed(self):
        other_post = Post.objects.create(author=self.post_owner, caption="Other")
        self.client.post(
            self.comments_url, {"content": "Hi"}, format="json", **self.commenter_headers
        )

        response = self.client.get(
            f"{POSTS_URL}{other_post.id}/comments/", **self.commenter_headers
        )

        self.assertEqual(response.data["results"], [])

    def test_empty_comment_is_rejected(self):
        response = self.client.post(
            self.comments_url, {"content": "   "}, format="json", **self.commenter_headers
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("content", response.data)

    def test_author_can_edit_comment(self):
        comment = Comment.objects.create(
            post=self.post, author=self.commenter, content="Before"
        )

        response = self.client.patch(
            f"/api/comments/{comment.id}/",
            {"content": "After"},
            format="json",
            **self.commenter_headers,
        )
        comment.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(comment.content, "After")

    def test_post_owner_cannot_edit_foreign_comment(self):
        comment = Comment.objects.create(
            post=self.post, author=self.commenter, content="Not mine to edit"
        )

        response = self.client.patch(
            f"/api/comments/{comment.id}/",
            {"content": "Hacked"},
            format="json",
            **self.post_owner_headers,
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_comment_author_can_delete_own_comment(self):
        comment = Comment.objects.create(
            post=self.post, author=self.commenter, content="Bye"
        )

        response = self.client.delete(
            f"/api/comments/{comment.id}/", **self.commenter_headers
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())

    def test_post_owner_can_delete_comment_for_moderation(self):
        comment = Comment.objects.create(
            post=self.post, author=self.commenter, content="Spam"
        )

        response = self.client.delete(
            f"/api/comments/{comment.id}/", **self.post_owner_headers
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())

    def test_unrelated_user_cannot_delete_comment(self):
        comment = Comment.objects.create(
            post=self.post, author=self.commenter, content="Leave it"
        )

        response = self.client.delete(
            f"/api/comments/{comment.id}/", **self.third_headers
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_comment_endpoints_require_authentication(self):
        post_attempt = self.client.post(
            self.comments_url, {"content": "anon"}, format="json"
        )
        list_attempt = self.client.get(self.comments_url)

        self.assertEqual(post_attempt.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(list_attempt.status_code, status.HTTP_401_UNAUTHORIZED)


class FeedEndpointTests(APITestCase):
    """Covers GET /api/feed/ — followed authors plus the viewer's own posts."""

    FEED_URL = "/api/feed/"

    def setUp(self):
        self.viewer = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.followed = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.unfollowed = User.objects.create_user(
            username="zainab", email="zainab@example.com", password="StrongPass789!"
        )
        from follows.models import Follow

        Follow.objects.create(follower=self.viewer, followed=self.followed)
        self.access = str(RefreshToken.for_user(self.viewer).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}

    def test_feed_contains_own_and_followed_posts_only(self):
        Post.objects.create(author=self.viewer, caption="mine")
        Post.objects.create(author=self.followed, caption="followed")
        Post.objects.create(author=self.unfollowed, caption="excluded")

        response = self.client.get(self.FEED_URL, **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        captions = [row["caption"] for row in response.data["results"]]
        self.assertEqual(sorted(captions), ["followed", "mine"])

    def test_feed_includes_own_posts_even_without_follows(self):
        viewer = self.unfollowed  # fresh user with no follow rows
        Post.objects.create(author=viewer, caption="lonely")

        access = str(RefreshToken.for_user(viewer).access_token)
        headers = {"HTTP_AUTHORIZATION": f"Bearer {access}"}
        response = self.client.get(self.FEED_URL, **headers)

        captions = [row["caption"] for row in response.data["results"]]
        self.assertEqual(captions, ["lonely"])

    def test_feed_sorts_newest_first(self):
        Post.objects.create(author=self.followed, caption="older")
        Post.objects.create(author=self.viewer, caption="newer")

        response = self.client.get(self.FEED_URL, **self.auth_headers)

        captions = [row["caption"] for row in response.data["results"]]
        self.assertEqual(captions[0], "newer")

    def test_feed_payload_carries_engagement_fields(self):
        post = Post.objects.create(author=self.followed, caption="engage")
        Comment.objects.create(
            post=post, author=self.viewer, content="hello"
        )

        response = self.client.get(self.FEED_URL, **self.auth_headers)

        row = response.data["results"][0]
        self.assertEqual(row["like_count"], 0)
        self.assertEqual(row["comments_count"], 1)
        self.assertFalse(row["liked_by_me"])
        self.assertEqual(row["author"]["username"], "ayesha")

    def test_feed_requires_authentication(self):
        response = self.client.get(self.FEED_URL)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class DatabaseIntegrityTests(APITestCase):
    """Proves the schema-level rules the API relies on.

    These tests insert rows directly through the ORM, bypassing view-level
    validation on purpose: the unique and check constraints, foreign keys,
    and cascades must hold no matter which code path writes to the database.
    """

    def setUp(self):
        self.author = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        self.reader = User.objects.create_user(
            username="ayesha", email="ayesha@example.com", password="StrongPass456!"
        )
        self.post = Post.objects.create(author=self.author, caption="Target")

    def test_duplicate_like_row_is_blocked_by_unique_constraint(self):
        PostLike.objects.create(post=self.post, user=self.reader)

        from django.db import IntegrityError, transaction

        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                PostLike.objects.create(post=self.post, user=self.reader)

    def test_like_requires_existing_user_and_post(self):
        from django.db import IntegrityError, transaction

        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                PostLike.objects.create(post_id=self.post.id, user_id=999999)

    def test_duplicate_notification_is_blocked_by_unique_constraint(self):
        from notifications.models import Notification

        first = Notification.objects.create(
            recipient=self.author, actor=self.reader, verb="like", post=self.post
        )
        self.assertIsNotNone(first)

        from django.db import IntegrityError, transaction

        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                Notification.objects.create(
                    recipient=self.author,
                    actor=self.reader,
                    verb="like",
                    post=self.post,
                )

    def test_deleting_user_cascades_every_dependent_row(self):
        from follows.models import Follow
        from notifications.models import Notification
        from posts.models import PostImage

        PostImage.objects.create(post=self.post, public_id="minisocial/posts/x")
        PostLike.objects.create(post=self.post, user=self.reader)
        Comment.objects.create(
            post=self.post, author=self.reader, content="Cascade me"
        )
        Follow.objects.create(follower=self.reader, followed=self.author)
        Notification.objects.create(
            recipient=self.author, actor=self.reader, verb="follow"
        )

        self.author.delete()

        self.assertEqual(Post.objects.count(), 0)
        self.assertEqual(PostImage.objects.count(), 0)
        self.assertEqual(PostLike.objects.count(), 0)
        self.assertEqual(Comment.objects.count(), 0)
        self.assertEqual(Follow.objects.count(), 0)
        self.assertEqual(Notification.objects.count(), 0)

    def test_deleting_post_cascades_engagement_rows(self):
        from notifications.models import Notification
        from posts.models import PostImage

        PostImage.objects.create(post=self.post, public_id="minisocial/posts/y")
        PostLike.objects.create(post=self.post, user=self.reader)
        Comment.objects.create(
            post=self.post, author=self.reader, content="Cascade me too"
        )
        Notification.objects.create(
            recipient=self.author, actor=self.reader, verb="like", post=self.post
        )

        self.post.delete()

        self.assertEqual(PostImage.objects.count(), 0)
        self.assertEqual(PostLike.objects.count(), 0)
        self.assertEqual(Comment.objects.count(), 0)
        self.assertEqual(Notification.objects.count(), 0)


class FeedQueryBudgetTests(APITestCase):
    """Guards against N+1 queries on the feed endpoint.

    A feed page must stay within a small fixed query budget no matter how
    many posts, likes or comments it renders; per-post queries would blow
    this budget immediately and fail the test.
    """

    FEED_URL = "/api/feed/"

    def setUp(self):
        from django.test.utils import CaptureQueriesContext  # noqa: F401

        self.viewer = User.objects.create_user(
            username="yusuf", email="yusuf@example.com", password="StrongPass123!"
        )
        authors = []
        for index in range(3):
            author = User.objects.create_user(
                username=f"author{index}",
                email=f"author{index}@example.com",
                password="StrongPass456!",
            )
            authors.append(author)
            Post.objects.create(author=author, caption=f"Post {index}")
        self.access = str(RefreshToken.for_user(self.viewer).access_token)
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.access}"}
        # The feed only shows followed authors plus the viewer's own posts,
        # so the viewer must follow someone for the page to have content.
        from follows.models import Follow

        for author in authors:
            Follow.objects.create(follower=self.viewer, followed=author)

    def test_feed_page_stays_within_query_budget(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as context:
            response = self.client.get(self.FEED_URL, **self.auth_headers)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 3)
        # Budget: authenticate user (1), followed ids (1), feed page with
        # annotations and joined author/profile/image (1-2). Anything close
        # to the page size signals per-post queries creeping back in.
        self.assertLessEqual(len(context.captured_queries), 6)
