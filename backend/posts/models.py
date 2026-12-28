"""Models for the posts app, matching the approved normalized schema."""

from django.conf import settings
from django.db import models


class Post(models.Model):
    """A post authored by one user, stored in the `posts` table."""

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts",
    )
    caption = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "posts"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["author", "created_at"], name="idx_posts_author_created"
            )
        ]

    def __str__(self):
        return f"Post {self.pk} by {self.author.username}"

    def get_image(self):
        """Returns the related PostImage row, or None when there is none.

        Reverse one-to-one access raises PostImage.DoesNotExist instead of
        returning None, so every reader goes through this safe method.
        """
        try:
            return self.image
        except PostImage.DoesNotExist:
            return None


class PostImage(models.Model):
    """Cloudinary asset metadata for one post (`post_images` table).

    The OneToOneField enforces the approved rule "at most one image per
    post" at the database level, exactly like the UNIQUE(post_id) constraint.
    """

    post = models.OneToOneField(
        Post, on_delete=models.CASCADE, related_name="image"
    )
    public_id = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "post_images"

    def __str__(self):
        return f"Image for post {self.post_id} ({self.public_id})"


class PostLike(models.Model):
    """Which user liked which post (`post_likes` table).

    Unliking deletes this row; there is no mutable flag to update.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes"
    )
    post = models.ForeignKey(
        Post, on_delete=models.CASCADE, related_name="likes"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "post_likes"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "post"], name="uq_likes_user_post"
            )
        ]

    def __str__(self):
        return f"{self.user.username} likes post {self.post_id}"


class Comment(models.Model):
    """A text reaction by one user on one post (`comments` table)."""

    post = models.ForeignKey(
        Post, on_delete=models.CASCADE, related_name="comments"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments"
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "comments"
        ordering = ("created_at",)
        indexes = [
            models.Index(
                fields=["post", "created_at"], name="idx_comments_post_created"
            )
        ]

    def __str__(self):
        return f"Comment by {self.author.username} on post {self.post_id}"
