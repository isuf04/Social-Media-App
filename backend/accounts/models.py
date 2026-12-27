"""Models for the accounts app: the custom user and its profile."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """MiniSocial account, mapped to the `users` table of the approved schema.

    Inherits username, password hash and activation flags from AbstractUser.
    The only schema change is a globally-unique email, so registration can
    guarantee the business rule "one account per email".
    """

    email = models.EmailField("email address", unique=True)

    # `createsuperuser` prompts for username (USERNAME_FIELD) and then email.
    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "users"

    def __str__(self):
        return self.username


class Profile(models.Model):
    """Domain data about a user, mapped to the `user_profiles` table.

    Only the Cloudinary public id is stored; avatar URLs are derived from it,
    which keeps the relation free of transitive dependencies (3NF).
    """

    user = models.OneToOneField(
        "accounts.User", on_delete=models.CASCADE, related_name="profile"
    )
    bio = models.CharField(max_length=500, blank=True)
    avatar_public_id = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_profiles"

    def __str__(self):
        return f"Profile of {self.user.username}"
