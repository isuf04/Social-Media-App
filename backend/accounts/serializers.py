"""Serializers for accounts — auth, profiles, password, mute."""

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
ALLOWED_AVATAR_T = {"image/jpeg", "image/png", "image/webp"}


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model  = User
        fields = ("id", "username", "email", "password", "first_name", "last_name")
        read_only_fields = ("id",)

    def validate(self, attrs):
        tentative = User(username=attrs.get("username", ""), email=attrs.get("email", ""))
        try:
            validate_password(attrs["password"], tentative)
        except DjangoValidationError as e:
            raise serializers.ValidationError({"password": e.messages})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        fields = ("id", "username", "email", "first_name", "last_name", "date_joined")


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if user is None:
            raise serializers.ValidationError("Invalid username or password.")
        if not user.is_active:
            raise serializers.ValidationError("Account disabled.")
        refresh = RefreshToken.for_user(user)
        return {"user": user, "access": str(refresh.access_token), "refresh": str(refresh)}


def author_summary(user):
    return {
        "id":         user.id,
        "username":   user.username,
        "avatar_url": avatar_storage.build_url(user.profile.avatar_public_id),
        "is_online":  user.profile.is_online,
    }


class ProfileSerializer(serializers.ModelSerializer):
    bio                 = serializers.CharField(source="profile.bio",         read_only=True)
    website             = serializers.CharField(source="profile.website",     read_only=True)
    is_private          = serializers.BooleanField(source="profile.is_private",  read_only=True)
    totp_enabled        = serializers.BooleanField(source="profile.totp_enabled", read_only=True)
    is_online           = serializers.BooleanField(source="profile.is_online",   read_only=True)
    last_seen           = serializers.DateTimeField(source="profile.last_seen",   read_only=True)
    completion_percent  = serializers.IntegerField(source="profile.completion_percent", read_only=True)
    avatar_url          = serializers.SerializerMethodField()
    followers_count     = serializers.SerializerMethodField()
    following_count     = serializers.SerializerMethodField()
    posts_count         = serializers.SerializerMethodField()
    is_self             = serializers.SerializerMethodField()
    is_following        = serializers.SerializerMethodField()
    is_blocked          = serializers.SerializerMethodField()
    is_muted            = serializers.SerializerMethodField()
    follows_you         = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = (
            "id", "username", "first_name", "last_name",
            "bio", "website", "is_private", "totp_enabled",
            "is_online", "last_seen", "completion_percent",
            "avatar_url", "followers_count", "following_count", "posts_count",
            "is_self", "is_following", "is_blocked", "is_muted", "follows_you",
        )

    def get_avatar_url(self, u):
        return avatar_storage.build_url(u.profile.avatar_public_id)

    def get_followers_count(self, u):
        return Follow.objects.filter(followed=u).count()

    def get_following_count(self, u):
        return Follow.objects.filter(follower=u).count()

    def get_posts_count(self, u):
        return Post.objects.filter(author=u).count()

    def get_is_self(self, u):
        return u == self.context["request"].user

    def get_is_following(self, u):
        req = self.context["request"].user
        return False if req == u else Follow.objects.filter(follower=req, followed=u).exists()

    def get_is_blocked(self, u):
        from accounts.models import Block
        req = self.context["request"].user
        return False if req == u else Block.objects.filter(blocker=req, blocked=u).exists()

    def get_is_muted(self, u):
        from accounts.models import MutedUser
        req = self.context["request"].user
        return False if req == u else MutedUser.objects.filter(muter=req, muted=u).exists()

    def get_follows_you(self, u):
        """Does this user follow me?"""
        req = self.context["request"].user
        return False if req == u else Follow.objects.filter(follower=u, followed=req).exists()


class UserSummarySerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField()
    is_online  = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = ("id", "username", "avatar_url", "is_online")

    def get_avatar_url(self, u):
        return avatar_storage.build_url(u.profile.avatar_public_id)

    def get_is_online(self, u):
        return u.profile.is_online


class ProfileUpdateSerializer(serializers.Serializer):
    bio        = serializers.CharField(required=False, allow_blank=True, max_length=500)
    website    = serializers.URLField(required=False, allow_blank=True)
    is_private = serializers.BooleanField(required=False)
    avatar     = serializers.ImageField(write_only=True, required=False)

    def validate_avatar(self, f):
        return validate_image_upload(f, MAX_AVATAR_BYTES, ALLOWED_AVATAR_T, "Avatar")


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_password(self, v):
        try:
            validate_password(v, self.context["request"].user)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return v

    def validate_old_password(self, v):
        if not self.context["request"].user.check_password(v):
            raise serializers.ValidationError("Current password is incorrect.")
        return v
