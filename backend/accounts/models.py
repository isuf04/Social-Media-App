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
    user = models.OneToOneField(
        "accounts.User", on_delete=models.CASCADE, related_name="profile"
    )
    bio = models.CharField(max_length=500, blank=True)
    avatar_public_id = models.CharField(max_length=255, blank=True)
    website = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_profiles"

    def __str__(self):
        return f"Profile of {self.user.username}"


class Block(models.Model):
    """User blocking — blocked user cannot see blocker's content."""
    blocker = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="blocking"
    )
    blocked = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="blocked_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "blocks"
        constraints = [
            models.UniqueConstraint(fields=["blocker", "blocked"], name="uq_block_pair"),
            models.CheckConstraint(
                condition=~models.Q(blocker=models.F("blocked")),
                name="chk_no_self_block",
            ),
        ]

    def __str__(self):
        return f"{self.blocker.username} blocked {self.blocked.username}"
