"""Serializers for the posts app."""

from django.db import transaction
from rest_framework import serializers

from accounts.services import post_image_storage

from .models import Post, PostImage

MAX_POST_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_POST_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


class PostSerializer(serializers.ModelSerializer):
    """Read representation of a post for lists, feeds and detail views."""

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
        image = post.get_image()
        if image is None:
            return None
        return post_image_storage.build_url(image.public_id)


class PostWriteSerializer(serializers.ModelSerializer):
    """Validated input for creating and updating posts.

    A post must carry at least a caption or an image (approved business
    rule), so both fields are individually optional but jointly required.
    The image file is write-only; only its Cloudinary reference is persisted.
    """

    caption = serializers.CharField(required=False, allow_blank=True)
    image = serializers.ImageField(write_only=True, required=False)

    class Meta:
        model = Post
        fields = ("id", "caption", "image")
        read_only_fields = ("id",)

    def validate_image(self, file):
        if file.size > MAX_POST_IMAGE_BYTES:
            raise serializers.ValidationError("Image must be 5 MB or smaller.")
        if file.content_type not in ALLOWED_POST_IMAGE_TYPES:
            raise serializers.ValidationError(
                "Image must be a JPEG, PNG or WebP file."
            )
        return file

    def validate(self, attrs):
        # On updates only the fields actually present in the request count.
        incoming_caption = attrs.get("caption", None)
        incoming_image = attrs.get("image", None)
        if self.instance is None:
            if not (incoming_caption or incoming_image):
                raise serializers.ValidationError(
                    "A post needs at least a caption or an image."
                )
        else:
            keeps_caption = incoming_caption is None or bool(incoming_caption)
            keeps_image = incoming_image is not None or self.instance.get_image() is not None
            if not (keeps_caption or keeps_image):
                raise serializers.ValidationError(
                    "A post cannot be left without both caption and image."
                )
        return attrs

    def create(self, validated_data):
        uploaded_file = validated_data.pop("image", None)
        # The author always comes from the authenticated request, never from
        # client-supplied data, so a post can never be created for someone else.
        validated_data["author"] = self.context["request"].user

        with transaction.atomic():
            post = Post.objects.create(**validated_data)
            if uploaded_file is not None:
                public_id = post_image_storage.upload(uploaded_file)
                PostImage.objects.create(post=post, public_id=public_id)
        return post

    def update(self, instance, validated_data):
        uploaded_file = validated_data.pop("image", None)

        with transaction.atomic():
            instance.caption = validated_data.get("caption", instance.caption)
            instance.save()
            replaced_public_id = None
            if uploaded_file is not None:
                existing = instance.get_image()
                if existing is not None:
                    replaced_public_id = existing.public_id
                    existing.delete()
                public_id = post_image_storage.upload(uploaded_file)
                PostImage.objects.create(post=instance, public_id=public_id)
        # Remote asset cleanup happens after commit; if it ever fails the
        # database stays consistent and the old remote asset is orphaned.
        if replaced_public_id:
            post_image_storage.delete(replaced_public_id)
        return instance
