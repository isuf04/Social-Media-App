"""Models for the posts app."""

from django.conf import settings
from django.db import models


class Post(models.Model):
    author       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    caption      = models.TextField(blank=True)
    is_pinned    = models.BooleanField(default=False)          # Pin post to profile
    views_count  = models.PositiveIntegerField(default=0)      # Post views counter
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "posts"
        ordering = ("-created_at",)
        indexes  = [models.Index(fields=["author", "created_at"], name="idx_posts_author_created")]

    def __str__(self):
        return f"Post {self.pk} by {self.author.username}"

    def get_image(self):
        # Reads the prefetched cache when available (PostImage.Meta ordering
        # is "order"), so list endpoints never issue a per-post query.
        images = list(self.images.all())
        return images[0] if images else None

    def get_images(self):
        return self.images.all()

    def increment_views(self, user):
        """Increment view count — only count unique views per user."""
        if not PostView.objects.filter(post=self, user=user).exists():
            PostView.objects.create(post=self, user=user)
            Post.objects.filter(pk=self.pk).update(views_count=models.F("views_count") + 1)


class PostImage(models.Model):
    post      = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="images")
    public_id = models.CharField(max_length=255)
    order     = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "post_images"
        ordering = ("order",)


class PostView(models.Model):
    """Unique post view tracker."""
    post      = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="post_views")
    user      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="post_views")
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table    = "post_views"
        constraints = [models.UniqueConstraint(fields=["post", "user"], name="uq_post_view")]


class PostLike(models.Model):
    user      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes")
    post      = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table    = "post_likes"
        constraints = [models.UniqueConstraint(fields=["user", "post"], name="uq_likes_user_post")]


class CommentLike(models.Model):
    """Like on a comment."""
    user      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comment_likes")
    comment   = models.ForeignKey("Comment", on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table    = "comment_likes"
        constraints = [models.UniqueConstraint(fields=["user", "comment"], name="uq_comment_like")]


class SavedPost(models.Model):
    user      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_posts")
    post      = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="saves")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table    = "saved_posts"
        ordering    = ("-created_at",)
        constraints = [models.UniqueConstraint(fields=["user", "post"], name="uq_saved_user_post")]


class Hashtag(models.Model):
    name  = models.CharField(max_length=100, unique=True)
    posts = models.ManyToManyField(Post, related_name="hashtags", blank=True)

    class Meta:
        db_table = "hashtags"

    def __str__(self):
        return f"#{self.name}"


class Comment(models.Model):
    post      = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments")
    parent    = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies")
    content   = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "comments"
        ordering = ("created_at",)
        indexes  = [models.Index(fields=["post", "created_at"], name="idx_comments_post_created")]


class Report(models.Model):
    class Reason(models.TextChoices):
        SPAM       = "spam",       "Spam"
        HATE       = "hate",       "Hate Speech"
        VIOLENCE   = "violence",   "Violence"
        NUDITY     = "nudity",     "Nudity"
        HARASSMENT = "harassment", "Harassment"
        OTHER      = "other",      "Other"

    class Status(models.TextChoices):
        PENDING   = "pending",   "Pending"
        REVIEWED  = "reviewed",  "Reviewed"
        REMOVED   = "removed",   "Post Removed"
        DISMISSED = "dismissed", "Dismissed"

    reporter    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports_made")
    post        = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="reports")
    reason      = models.CharField(max_length=15, choices=Reason.choices, default=Reason.OTHER)
    details     = models.TextField(blank=True)
    status      = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at  = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table    = "reports"
        ordering    = ("-created_at",)
        constraints = [models.UniqueConstraint(fields=["reporter", "post"], name="uq_report")]
