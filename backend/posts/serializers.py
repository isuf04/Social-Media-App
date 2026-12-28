"""Serializers for the posts app. Post CRUD endpoints come in the posts module."""

from rest_framework import serializers

from accounts.services import post_image_storage

from .models import Post


class PostSerializer(serializers.ModelSerializer):
    """Representation of a post as it appears in lists and feeds."""

    author = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ("id", "author", "caption", "image_url", "created_at", "updated_at")

    def get_author(self, post):
        profile = post.author.profile
        return {
            "id": post.author.id,
            "username": post.author.username,
            "avatar_url": post_image_storage.build_url(profile.avatar_public_id),
        }

    def get_image_url(self, post):
        image = getattr(post, "image", None)
        if image is None:
            return None
        return post_image_storage.build_url(image.public_id)
