"""Serializers for posts — with views, pin, comment likes, copy caption."""

import re
from django.db import transaction
from rest_framework import serializers

from accounts.serializers import author_summary
from accounts.services import ImageUploadError, post_image_storage
from accounts.validators import validate_image_upload

from .models import Comment, CommentLike, Hashtag, Post, PostImage, Report, SavedPost

MAX_IMAGE_BYTES     = 5 * 1024 * 1024
ALLOWED_TYPES       = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGES_PER_POST = 5


def sync_hashtags(post, caption):
    tags = set(t.lower() for t in re.findall(r"#(\w+)", caption or ""))
    post.hashtags.clear()
    for tag in tags:
        obj, _ = Hashtag.objects.get_or_create(name=tag)
        obj.posts.add(post)


class PostImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model  = PostImage
        fields = ("id", "url", "order")

    def get_url(self, img):
        return post_image_storage.build_url(img.public_id)


class PostSerializer(serializers.ModelSerializer):
    author         = serializers.SerializerMethodField()
    images         = PostImageSerializer(many=True, read_only=True, source="get_images")
    image_url      = serializers.SerializerMethodField()
    like_count     = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    liked_by_me    = serializers.SerializerMethodField()
    saved_by_me    = serializers.SerializerMethodField()
    hashtags       = serializers.SerializerMethodField()
    views_count    = serializers.IntegerField(read_only=True)
    is_pinned      = serializers.BooleanField(read_only=True)

    class Meta:
        model  = Post
        fields = (
            "id", "author", "caption",
            "images", "image_url",
            "like_count", "comments_count",
            "liked_by_me", "saved_by_me",
            "hashtags", "views_count", "is_pinned",
            "created_at", "updated_at",
        )

    def get_author(self, post):
        return author_summary(post.author)

    def get_image_url(self, post):
        img = post.get_image()
        return post_image_storage.build_url(img.public_id) if img else None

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


class PostWriteSerializer(serializers.Serializer):
    caption = serializers.CharField(required=False, allow_blank=True, default="")
    images  = serializers.ListField(child=serializers.ImageField(), required=False, allow_empty=True)

    def validate_images(self, files):
        if len(files) > MAX_IMAGES_PER_POST:
            raise serializers.ValidationError(f"Maximum {MAX_IMAGES_PER_POST} images per post.")
        for f in files:
            validate_image_upload(f, MAX_IMAGE_BYTES, ALLOWED_TYPES, "Image")
        return files

    def validate(self, attrs):
        if self.instance is None and not attrs.get("caption") and not attrs.get("images"):
            raise serializers.ValidationError("Add a caption or at least one image.")
        return attrs

    def create(self, validated_data):
        files   = validated_data.pop("images", [])
        caption = validated_data.get("caption", "")
        author  = self.context["request"].user
        with transaction.atomic():
            post = Post.objects.create(author=author, caption=caption)
            for i, f in enumerate(files):
                try:
                    public_id = post_image_storage.upload(f)
                except ImageUploadError as exc:
                    raise serializers.ValidationError({"images": [str(exc)]})
                PostImage.objects.create(post=post, public_id=public_id, order=i)
            sync_hashtags(post, caption)
        return post

    def update(self, instance, validated_data):
        files   = validated_data.pop("images", None)
        caption = validated_data.get("caption", instance.caption)
        with transaction.atomic():
            instance.caption = caption
            instance.save()
            if files is not None:
                for old in instance.images.all():
                    post_image_storage.delete(old.public_id)
                instance.images.all().delete()
                for i, f in enumerate(files):
                    try:
                        public_id = post_image_storage.upload(f)
                    except ImageUploadError as exc:
                        raise serializers.ValidationError({"images": [str(exc)]})
                    PostImage.objects.create(post=instance, public_id=public_id, order=i)
            sync_hashtags(instance, caption)
        return instance


class ReplySerializer(serializers.ModelSerializer):
    author      = serializers.SerializerMethodField()
    like_count  = serializers.SerializerMethodField()
    liked_by_me = serializers.SerializerMethodField()

    class Meta:
        model  = Comment
        fields = ("id", "author", "content", "like_count", "liked_by_me", "created_at")

    def get_author(self, c):
        return author_summary(c.author)

    def get_like_count(self, c):
        return c.likes.count()

    def get_liked_by_me(self, c):
        req = self.context.get("request")
        if not req or not req.user.is_authenticated:
            return False
        return CommentLike.objects.filter(user=req.user, comment=c).exists()


class CommentSerializer(serializers.ModelSerializer):
    author        = serializers.SerializerMethodField()
    replies       = serializers.SerializerMethodField()
    replies_count = serializers.SerializerMethodField()
    like_count    = serializers.SerializerMethodField()
    liked_by_me   = serializers.SerializerMethodField()

    class Meta:
        model  = Comment
        fields = ("id", "author", "content", "like_count", "liked_by_me",
                  "replies_count", "replies", "created_at", "updated_at")

    def get_author(self, c):
        return author_summary(c.author)

    def get_replies(self, c):
        qs = c.replies.select_related("author", "author__profile").order_by("created_at")[:2]
        return ReplySerializer(qs, many=True, context=self.context).data

    def get_replies_count(self, c):
        return c.replies.count()

    def get_like_count(self, c):
        return c.likes.count()

    def get_liked_by_me(self, c):
        req = self.context.get("request")
        if not req or not req.user.is_authenticated:
            return False
        return CommentLike.objects.filter(user=req.user, comment=c).exists()


class CommentWriteSerializer(serializers.ModelSerializer):
    content   = serializers.CharField(max_length=1000)
    parent_id = serializers.IntegerField(required=False, allow_null=True)

    class Meta:
        model  = Comment
        fields = ("id", "content", "parent_id")
        read_only_fields = ("id",)

    def validate_content(self, v):
        if not v.strip():
            raise serializers.ValidationError("Comment cannot be empty.")
        return v

    def validate_parent_id(self, v):
        if v is not None:
            if not Comment.objects.filter(pk=v, post_id=self.context["post_id"], parent__isnull=True).exists():
                raise serializers.ValidationError("Invalid parent comment.")
        return v

    def create(self, validated_data):
        validated_data["post_id"] = self.context["post_id"]
        validated_data["author"]  = self.context["request"].user
        return Comment.objects.create(**validated_data)

    def update(self, instance, validated_data):
        instance.content = validated_data.get("content", instance.content)
        instance.save()
        return instance


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Report
        fields = ("id", "reason", "details")

    def create(self, validated_data):
        validated_data["reporter"] = self.context["request"].user
        validated_data["post_id"]  = self.context["post_id"]
        return Report.objects.create(**validated_data)
