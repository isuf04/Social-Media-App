"""Models for the follows app, matching the approved normalized schema."""

from django.conf import settings
from django.db import models


class Follow(models.Model):
    """A directed follow relationship (`follows` table).

    The unique pair constraint forbids duplicate follows; the check
    constraint forbids self-follows. Both are also enforced in the API layer
    later so users receive clean validation errors instead of database ones.
    """

    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="outgoing_follows",
    )
    followed = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="incoming_follows",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "follows"
        constraints = [
            models.UniqueConstraint(
                fields=["follower", "followed"], name="uq_follows_pair"
            ),
            models.CheckConstraint(
                condition=~models.Q(follower=models.F("followed")),
                name="chk_no_self_follow",
            ),
        ]

    def __str__(self):
        return f"{self.follower.username} follows {self.followed.username}"
