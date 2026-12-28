"""Central notification creation and cleanup logic.

Every feature that can notify (likes, comments, follows) calls this one
service, so notification rules — never notify yourself, deduplicate events —
live in exactly one place and cannot drift between apps.
"""

from .models import Notification


class NotificationService:
    """Single entry point for producing and removing notifications."""

    @staticmethod
    def notify(recipient, actor, verb, post=None):
        """Records an event unless the actor is the recipient.

        get_or_create both deduplicates (with the unique constraint for
        post-linked verbs) and keeps repeated follow cycles from piling up
        rows with a NULL post reference.
        """
        if recipient == actor:
            return None
        notification, _ = Notification.objects.get_or_create(
            recipient=recipient, actor=actor, verb=verb, post=post
        )
        return notification

    @staticmethod
    def remove(actor, verb, recipient=None, post=None):
        """Drops notifications when the underlying action is undone.

        Used by unlike, comment deletion and unfollow so the notification
        list reflects the current relationship state.
        """
        queryset = Notification.objects.filter(actor=actor, verb=verb)
        if recipient is not None:
            queryset = queryset.filter(recipient=recipient)
        if post is not None:
            queryset = queryset.filter(post=post)
        queryset.delete()
