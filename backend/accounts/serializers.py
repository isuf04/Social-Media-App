"""Serializers for authentication, profiles, and new features."""

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from follows.models import Follow
from posts.models import Post

from .models import User
from .services import avatar_storage
from .validators import validate_image_upload

MAX_AVATAR_BYTES = 5 * 1024 * 1024
ALLOWED_AVATAR_TYPES = {"image/jpeg", "image/png", "image/webp"}


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "first_name", "last_name")
        read_only_fields = ("id",)

    def validate(self, attrs):
        tentative_user = User(username=attrs.get("username", ""), email=attrs.get("email", ""))
        try:
            validate_password(attrs["password"], tentative_user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "date_joined")


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if user is None:
            raise serializers.ValidationError("Invalid username or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account is disabled.")
        refresh = RefreshToken.for_user(user)
        return {"user": user, "access": str(refresh.access_token), "refresh": str(refresh)}


def author_summary(user):
    return {
        "id": user.id,
        "username": user.username,
        "avatar_url": avatar_storage.build_url(user.profile.avatar_public_id),
    }


class ProfileSerializer(serializers.ModelSerializer):
    bio = serializers.CharField(source="profile.bio", read_only=True)
    website = serializers.CharField(source="profile.website", read_only=True)
    avatar_url = serializers.SerializerMethodField()
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    posts_count = serializers.SerializerMethodField()
    is_self = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()
    is_blocked = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id", "username", "first_name", "last_name",
            "bio", "website", "avatar_url",
            "followers_count", "following_count", "posts_count",
            "is_self", "is_following", "is_blocked",
        )

    def get_avatar_url(self, user):
        return avatar_storage.build_url(user.profile.avatar_public_id)

    def get_followers_count(self, user):
        return Follow.objects.filter(followed=user).count()

    def get_following_count(self, user):
        return Follow.objects.filter(follower=user).count()

    def get_posts_count(self, user):
        return Post.objects.filter(author=user).count()

    def get_is_self(self, user):
        return user == self.context["request"].user

    def get_is_following(self, user):
        from accounts.models import Block
        req = self.context["request"].user
        if req == user:
            return False
        return Follow.objects.filter(follower=req, followed=user).exists()

    def get_is_blocked(self, user):
        from accounts.models import Block
        req = self.context["request"].user
        if req == user:
            return False
        return Block.objects.filter(blocker=req, blocked=user).exists()


class UserSummarySerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "avatar_url")

    def get_avatar_url(self, user):
        return avatar_storage.build_url(user.profile.avatar_public_id)


class ProfileUpdateSerializer(serializers.Serializer):
    bio = serializers.CharField(required=False, allow_blank=True, max_length=500)
    website = serializers.URLField(required=False, allow_blank=True)
    avatar = serializers.ImageField(write_only=True, required=False)

    def validate_avatar(self, file):
        return validate_image_upload(file, MAX_AVATAR_BYTES, ALLOWED_AVATAR_TYPES, "Avatar")


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_password(self, value):
        try:
            validate_password(value, self.context["request"].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value
