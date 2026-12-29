"""Models for the accounts app."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    email = models.EmailField("email address", unique=True)
    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.username


class Profile(models.Model):
    user             = models.OneToOneField("accounts.User", on_delete=models.CASCADE, related_name="profile")
    bio              = models.CharField(max_length=500, blank=True)
    avatar_public_id = models.CharField(max_length=255, blank=True)
    website          = models.URLField(blank=True)
    is_private       = models.BooleanField(default=False)
    is_online        = models.BooleanField(default=False)       # Online status
    last_seen        = models.DateTimeField(null=True, blank=True)  # Last seen time
    totp_secret      = models.CharField(max_length=64, blank=True)
    totp_enabled     = models.BooleanField(default=False)
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_profiles"

    @property
    def completion_percent(self):
        """Profile completion percentage."""
        fields = [
            bool(self.bio),
            bool(self.avatar_public_id),
            bool(self.website),
            bool(self.user.first_name),
            bool(self.user.last_name),
        ]
        filled = sum(1 for f in fields if f)
        return int((filled / len(fields)) * 100)

    def __str__(self):
        return f"Profile of {self.user.username}"


class Block(models.Model):
    blocker    = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="blocking")
    blocked    = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="blocked_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table    = "blocks"
        constraints = [
            models.UniqueConstraint(fields=["blocker", "blocked"], name="uq_block_pair"),
            models.CheckConstraint(condition=~models.Q(blocker=models.F("blocked")), name="chk_no_self_block"),
        ]


class MutedUser(models.Model):
    """Mute a user — their posts won't appear in feed."""
    muter      = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="muting")
    muted      = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="muted_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table    = "muted_users"
        constraints = [
            models.UniqueConstraint(fields=["muter", "muted"], name="uq_mute_pair"),
            models.CheckConstraint(condition=~models.Q(muter=models.F("muted")), name="chk_no_self_mute"),
        ]


class RecentlyViewed(models.Model):
    user      = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="viewed_posts")
    post      = models.ForeignKey("posts.Post", on_delete=models.CASCADE, related_name="viewers")
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table    = "recently_viewed"
        ordering    = ("-viewed_at",)
        constraints = [models.UniqueConstraint(fields=["user", "post"], name="uq_recently_viewed")]
