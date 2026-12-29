"""Models for the posts app."""

from django.conf import settings
from django.db import models


class Post(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts"
    )
    caption = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "posts"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["author", "created_at"], name="idx_posts_author_created")
        ]

    def __str__(self):
        return f"Post {self.pk} by {self.author.username}"

    def get_image(self):
        try:
            return self.image
        except PostImage.DoesNotExist:
            return None

    def get_hashtags(self):
        """Extract hashtags from caption."""
        import re
        return re.findall(r"#(\w+)", self.caption or "")


class PostImage(models.Model):
    """Cloudinary image for a post. OneToOne = max 1 image per post."""
    post = models.OneToOneField(Post, on_delete=models.CASCADE, related_name="image")
    public_id = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "post_images"

    def __str__(self):
        return f"Image for post {self.post_id}"


class PostLike(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes"
    )
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "post_likes"
        constraints = [
            models.UniqueConstraint(fields=["user", "post"], name="uq_likes_user_post")
        ]


class SavedPost(models.Model):
    """Bookmark / saved posts — like Instagram's save feature."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_posts"
    )
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="saves")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "saved_posts"
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=["user", "post"], name="uq_saved_user_post")
        ]

    def __str__(self):
        return f"{self.user.username} saved post {self.post_id}"


class Hashtag(models.Model):
    """A unique hashtag tag."""
    name = models.CharField(max_length=100, unique=True)
    posts = models.ManyToManyField(Post, related_name="hashtags", blank=True)

    class Meta:
        db_table = "hashtags"

    def __str__(self):
        return f"#{self.name}"


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments"
    )
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies"
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "comments"
        ordering = ("created_at",)
        indexes = [
            models.Index(fields=["post", "created_at"], name="idx_comments_post_created")
        ]

    def __str__(self):
        return f"Comment by {self.author.username} on post {self.post_id}"
