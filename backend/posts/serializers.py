"""Serializers for the posts app (posts, images, likes, comments)."""

from django.db import transaction
from rest_framework import serializers

from accounts.serializers import author_summary
from accounts.services import (
    ImageUploadError,
    has_allowed_image_signature,
    post_image_storage,
)

from .models import Comment, Post, PostImage

MAX_POST_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_POST_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


class PostSerializer(serializers.ModelSerializer):
    """Read representation of a post for lists, feeds and detail views.

    `like_count`, `comments_count` and `liked_by_me` read annotated values
    when the queryset provided them (one query for the whole page) and fall
    back to per-post queries for freshly created instances.
    """

    author = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    like_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    liked_by_me = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = (
            "id",
            "author",
            "caption",
            "image_url",
            "like_count",
            "comments_count",
            "liked_by_me",
            "created_at",
            "updated_at",
        )

    def get_author(self, post):
        return author_summary(post.author)

    def get_image_url(self, post):
        image = post.get_image()
        if image is None:
            return None
        return post_image_storage.build_url(image.public_id)

    def get_like_count(self, post):
        annotated = getattr(post, "like_count", None)
        if annotated is not None:
            return annotated
        return post.likes.count()

    def get_comments_count(self, post):
        annotated = getattr(post, "comments_count", None)
        if annotated is not None:
            return annotated
        return post.comments.count()

    def get_liked_by_me(self, post):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return False
        annotated = getattr(post, "liked_by_me", None)
        if annotated is not None:
            return bool(annotated)
        return post.likes.filter(user=request.user).exists()


class PostWriteSerializer(serializers.ModelSerializer):
    """Validated input for creating and updating posts."""

    caption = serializers.CharField(required=False, allow_blank=True)
    image = serializers.ImageField(write_only=True, required=False)

    class Meta:
        model = Post
        fields = ("id", "caption", "image")
        read_only_fields = ("id",)

    def validate_image(self, file):
        if file.size > MAX_POST_IMAGE_BYTES:
            raise serializers.ValidationError("Image must be 5 MB or smaller.")
        if (
            file.content_type not in ALLOWED_POST_IMAGE_TYPES
            or not has_allowed_image_signature(file)
        ):
            raise serializers.ValidationError(
                "Image must be a JPEG, PNG or WebP file."
            )
        return file

    def validate(self, attrs):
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
        validated_data["author"] = self.context["request"].user

        with transaction.atomic():
            post = Post.objects.create(**validated_data)
            if uploaded_file is not None:
                try:
                    public_id = post_image_storage.upload(uploaded_file)
                except ImageUploadError as exc:
                    raise serializers.ValidationError({"image": [str(exc)]})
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
                try:
                    public_id = post_image_storage.upload(uploaded_file)
                except ImageUploadError as exc:
                    raise serializers.ValidationError({"image": [str(exc)]})
                PostImage.objects.create(post=instance, public_id=public_id)
        if replaced_public_id:
            post_image_storage.delete(replaced_public_id)
        return instance


class CommentSerializer(serializers.ModelSerializer):
    """Read representation of a comment."""

    author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "author", "content", "created_at", "updated_at")

    def get_author(self, comment):
        return author_summary(comment.author)


class CommentWriteSerializer(serializers.ModelSerializer):
    """Validated input for creating and updating comments."""

    content = serializers.CharField(max_length=1000)

    class Meta:
        model = Comment
        fields = ("id", "content")
        read_only_fields = ("id",)

    def validate_content(self, value):
        if not value.strip():
            raise serializers.ValidationError("Comment cannot be empty.")
        return value

    def create(self, validated_data):
        validated_data["post_id"] = self.context["post_id"]
        validated_data["author"] = self.context["request"].user
        return Comment.objects.create(**validated_data)

    def update(self, instance, validated_data):
        instance.content = validated_data.get("content", instance.content)
        instance.save()
        return instance
