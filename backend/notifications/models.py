"""Models for the notifications app."""

from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Verb(models.TextChoices):
        LIKE = "like", "Like"
        COMMENT = "comment", "Comment"
        FOLLOW = "follow", "Follow"
        MENTION = "mention", "Mention"
        REPLY = "reply", "Reply"
        SAVE = "save", "Save"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="performed_actions"
    )
    verb = models.CharField(max_length=10, choices=Verb.choices)
    post = models.ForeignKey(
        "posts.Post", on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["recipient", "is_read", "created_at"],
                name="idx_notif_recipient_unread",
            )
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient", "actor", "verb", "post"],
                name="uq_notifications_dedupe",
            )
        ]

    def __str__(self):
        return f"{self.actor.username} {self.verb} -> {self.recipient.username}"
