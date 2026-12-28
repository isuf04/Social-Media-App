"""Automated tests for the post management API."""

import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Post, PostImage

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
        avatar = SimpleUploadedFile(
            "avatar.png", make_png_bytes(), content_type="text/plain"
        )

        response = self.client.post(
            POSTS_URL,
            {"image": avatar},
            format="multipart",
            **self.auth_headers,
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("image", response.data)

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
