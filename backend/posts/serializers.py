"""Serializers for posts, images, likes, comments, saves, hashtags."""

import re

from django.db import transaction
from rest_framework import serializers

from accounts.serializers import author_summary
from accounts.services import ImageUploadError, post_image_storage
from accounts.validators import validate_image_upload

from .models import Comment, Hashtag, Post, PostImage, SavedPost

MAX_POST_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_POST_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


def sync_hashtags(post, caption):
    """Extract #tags from caption and sync the Hashtag M2M relation."""
    tags = set(t.lower() for t in re.findall(r"#(\w+)", caption or ""))
    post.hashtags.clear()
    for tag in tags:
        obj, _ = Hashtag.objects.get_or_create(name=tag)
        obj.posts.add(post)


class PostSerializer(serializers.ModelSerializer):
    """Full post read representation."""
    author = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    like_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    liked_by_me = serializers.SerializerMethodField()
    saved_by_me = serializers.SerializerMethodField()
    hashtags = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = (
            "id", "author", "caption", "image_url",
            "like_count", "comments_count",
            "liked_by_me", "saved_by_me",
            "hashtags", "created_at", "updated_at",
        )

    def get_author(self, post):
        return author_summary(post.author)

    def get_image_url(self, post):
        image = post.get_image()
        return post_image_storage.build_url(image.public_id) if image else None

    def get_like_count(self, post):
        v = getattr(post, "like_count", None)
        return v if v is not None else post.likes.count()

    def get_comments_count(self, post):
        v = getattr(post, "comments_count", None)
        return v if v is not None else post.comments.filter(parent__isnull=True).count()

    def get_liked_by_me(self, post):
        req = self.context.get("request")
        if not req or not req.user.is_authenticated:
            return False
        v = getattr(post, "liked_by_me", None)
        return bool(v) if v is not None else post.likes.filter(user=req.user).exists()

    def get_saved_by_me(self, post):
        req = self.context.get("request")
        if not req or not req.user.is_authenticated:
            return False
        v = getattr(post, "saved_by_me", None)
        return bool(v) if v is not None else SavedPost.objects.filter(user=req.user, post=post).exists()

    def get_hashtags(self, post):
        return [h.name for h in post.hashtags.all()]


class PostWriteSerializer(serializers.ModelSerializer):
    caption = serializers.CharField(required=False, allow_blank=True)
    image = serializers.ImageField(write_only=True, required=False)

    class Meta:
        model = Post
        fields = ("id", "caption", "image")
        read_only_fields = ("id",)

    def validate_image(self, file):
        return validate_image_upload(file, MAX_POST_IMAGE_BYTES, ALLOWED_POST_IMAGE_TYPES, "Image")

    def validate(self, attrs):
        caption = attrs.get("caption", None)
        image = attrs.get("image", None)
        if self.instance is None:
            if not (caption or image):
                raise serializers.ValidationError("A post needs at least a caption or an image.")
        else:
            keeps_caption = caption is None or bool(caption)
            keeps_image = image is not None or self.instance.get_image() is not None
            if not (keeps_caption or keeps_image):
                raise serializers.ValidationError("A post cannot be left without both caption and image.")
        return attrs

    def create(self, validated_data):
        uploaded_file = validated_data.pop("image", None)
        validated_data["author"] = self.context["request"].user
        with transaction.atomic():
            post = Post.objects.create(**validated_data)
            if uploaded_file:
                try:
                    public_id = post_image_storage.upload(uploaded_file)
                except ImageUploadError as exc:
                    raise serializers.ValidationError({"image": [str(exc)]})
                PostImage.objects.create(post=post, public_id=public_id)
            sync_hashtags(post, validated_data.get("caption", ""))
        return post

    def update(self, instance, validated_data):
        uploaded_file = validated_data.pop("image", None)
        with transaction.atomic():
            instance.caption = validated_data.get("caption", instance.caption)
            instance.save()
            replaced_public_id = None
            if uploaded_file:
                existing = instance.get_image()
                if existing:
                    replaced_public_id = existing.public_id
                    existing.delete()
                try:
                    public_id = post_image_storage.upload(uploaded_file)
                except ImageUploadError as exc:
                    raise serializers.ValidationError({"image": [str(exc)]})
                PostImage.objects.create(post=instance, public_id=public_id)
            sync_hashtags(instance, instance.caption)
        if replaced_public_id:
            post_image_storage.delete(replaced_public_id)
        return instance


class ReplySerializer(serializers.ModelSerializer):
    """Nested reply inside a comment."""
    author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "author", "content", "created_at")

    def get_author(self, c):
        return author_summary(c.author)


class CommentSerializer(serializers.ModelSerializer):
    """Comment with its replies nested inside."""
    author = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()
    replies_count = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "author", "content", "replies_count", "replies", "created_at", "updated_at")

    def get_author(self, c):
        return author_summary(c.author)

    def get_replies(self, c):
        # Only show first 2 replies inline; frontend loads more on demand
        qs = c.replies.select_related("author", "author__profile").order_by("created_at")[:2]
        return ReplySerializer(qs, many=True).data

    def get_replies_count(self, c):
        return c.replies.count()


class CommentWriteSerializer(serializers.ModelSerializer):
    content = serializers.CharField(max_length=1000)
    parent_id = serializers.IntegerField(required=False, allow_null=True)

    class Meta:
        model = Comment
        fields = ("id", "content", "parent_id")
        read_only_fields = ("id",)

    def validate_content(self, value):
        if not value.strip():
            raise serializers.ValidationError("Comment cannot be empty.")
        return value

    def validate_parent_id(self, value):
        if value is not None:
            post_id = self.context["post_id"]
            if not Comment.objects.filter(pk=value, post_id=post_id, parent__isnull=True).exists():
                raise serializers.ValidationError("Invalid parent comment.")
        return value

    def create(self, validated_data):
        validated_data["post_id"] = self.context["post_id"]
        validated_data["author"] = self.context["request"].user
        return Comment.objects.create(**validated_data)

    def update(self, instance, validated_data):
        instance.content = validated_data.get("content", instance.content)
        instance.save()
        return instance
