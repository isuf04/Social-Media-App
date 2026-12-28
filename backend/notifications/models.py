"""Models for the notifications app, matching the approved schema."""

from django.conf import settings
from django.db import models


class Notification(models.Model):
    """One event record for one recipient (`notifications` table).

    A plain nullable post foreign key replaces generic content-type
    machinery: `verb` names the event kind and `post_id` is set for like and
    comment events, NULL for follow events.
    """

    class Verb(models.TextChoices):
        LIKE = "like", "Like"
        COMMENT = "comment", "Comment"
        FOLLOW = "follow", "Follow"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="performed_actions",
    )
    verb = models.CharField(max_length=10, choices=Verb.choices)
    post = models.ForeignKey(
        "posts.Post",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["recipient", "is_read", "created_at"],
                name="idx_notifications_recipient_unread",
            )
        ]
        constraints = [
            # Collapses repeated like/comment spam from the same actor on the
            # same post into a single row; follow events are deduplicated by
            # the service layer because MySQL treats NULLs as distinct.
            models.UniqueConstraint(
                fields=["recipient", "actor", "verb", "post"],
                name="uq_notifications_dedupe",
            )
        ]

    def __str__(self):
        return f"{self.actor.username} {self.verb} -> {self.recipient.username}"
