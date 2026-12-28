"""Serializers for authentication and user profiles."""

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from follows.models import Follow
from posts.models import Post

from .models import User
from .services import avatar_storage, has_allowed_image_signature

MAX_AVATAR_BYTES = 5 * 1024 * 1024
ALLOWED_AVATAR_TYPES = {"image/jpeg", "image/png", "image/webp"}


class RegisterSerializer(serializers.ModelSerializer):
    """Turns request data into a validated User, hashing the password.

    `password` is write-only: DRF will refuse to serialize it back into any
    response, so hashed passwords can never leak through this serializer.
    Username and email uniqueness is validated here (400 responses) rather
    than crashing later at the database layer (500 responses).
    """

    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "first_name", "last_name")
        read_only_fields = ("id",)

    def validate(self, attrs):
        # Password policy check with enough context for the similarity
        # validator to compare the password against username and email.
        tentative_user = User(username=attrs.get("username", ""), email=attrs.get("email", ""))
        try:
            validate_password(attrs["password"], tentative_user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages})
        return attrs

    def create(self, validated_data):
        # create_user hashes the password and normalizes the email address.
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    """Read-only representation of a user. Never includes the password."""

    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "date_joined")


class LoginSerializer(serializers.Serializer):
    """Verifies credentials with Django's authenticate() and mints JWTs."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if user is None:
            raise serializers.ValidationError("Invalid username or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account is disabled.")

        refresh = RefreshToken.for_user(user)
        return {
            "user": user,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }


def author_summary(user):
    """One place that builds the author block reused by post and comment
    serializers, so avatar/username rendering logic is never duplicated."""
    return {
        "id": user.id,
        "username": user.username,
        "avatar_url": avatar_storage.build_url(user.profile.avatar_public_id),
    }


class ProfileSerializer(serializers.ModelSerializer):
    """Full profile payload for /api/users/me/ and /api/users/{id}/.

    Counts are computed per request from the relationship tables, never
    stored, so they can never disagree with the actual rows (3NF choice).
    """

    bio = serializers.CharField(source="profile.bio", read_only=True)
    avatar_url = serializers.SerializerMethodField()
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    posts_count = serializers.SerializerMethodField()
    is_self = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "bio",
            "avatar_url",
            "followers_count",
            "following_count",
            "posts_count",
            "is_self",
            "is_following",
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
        request_user = self.context["request"].user
        return Follow.objects.filter(follower=request_user, followed=user).exists()


class UserSummarySerializer(serializers.ModelSerializer):
    """Lightweight user representation for list endpoints."""

    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "avatar_url")

    def get_avatar_url(self, user):
        return avatar_storage.build_url(user.profile.avatar_public_id)


class ProfileUpdateSerializer(serializers.Serializer):
    """Validated input for PATCH /api/users/me/.

    Only bio and avatar can change through this endpoint; identity fields
    like username and email deliberately have no update path here.
    """

    bio = serializers.CharField(required=False, allow_blank=True, max_length=500)
    avatar = serializers.ImageField(write_only=True, required=False)

    def validate_avatar(self, file):
        if file.size > MAX_AVATAR_BYTES:
            raise serializers.ValidationError("Avatar must be 5 MB or smaller.")
        if (
            file.content_type not in ALLOWED_AVATAR_TYPES
            or not has_allowed_image_signature(file)
        ):
            raise serializers.ValidationError(
                "Avatar must be a JPEG, PNG or WebP image."
            )
        return file
