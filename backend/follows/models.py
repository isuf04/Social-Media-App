"""Models for the follows app — follow relationships and follow requests."""

from django.conf import settings
from django.db import models


class Follow(models.Model):
    """Confirmed follow relationship."""

    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="outgoing_follows"
    )
    followed = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="incoming_follows"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "follows"
        constraints = [
            models.UniqueConstraint(fields=["follower", "followed"], name="uq_follows_pair"),
            models.CheckConstraint(
                condition=~models.Q(follower=models.F("followed")),
                name="chk_no_self_follow",
            ),
        ]

    def __str__(self):
        return f"{self.follower.username} → {self.followed.username}"


class FollowRequest(models.Model):
    """Pending follow request for private accounts."""

    class Status(models.TextChoices):
        PENDING  = "pending",  "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"

    sender   = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_requests"
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_requests"
    )
    status     = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "follow_requests"
        constraints = [
            models.UniqueConstraint(fields=["sender", "receiver"], name="uq_follow_request"),
            models.CheckConstraint(
                condition=~models.Q(sender=models.F("receiver")),
                name="chk_no_self_request",
            ),
        ]

    def __str__(self):
        return f"{self.sender.username} → {self.receiver.username} ({self.status})"
