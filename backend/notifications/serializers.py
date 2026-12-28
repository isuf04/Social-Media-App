"""Serializers for the notifications app."""

from rest_framework import serializers

from accounts.serializers import author_summary
from accounts.services import post_image_storage

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    """Read representation of one notification event."""

    actor = serializers.SerializerMethodField()
    post = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ("id", "actor", "verb", "post", "is_read", "created_at")

    def get_actor(self, notification):
        return author_summary(notification.actor)

    def get_post(self, notification):
        post = notification.post
        if post is None:
            return None
        image = post.get_image()
        return {
            "id": post.id,
            "caption": post.caption,
            "image_url": (
                post_image_storage.build_url(image.public_id)
                if image is not None
                else None
            ),
        }
