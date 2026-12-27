"""Serializers for registration, login and safe user representation."""

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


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
    """Verifies credentials with Django's authenticate() and mints JWTs.

    authenticate() runs Django's password hashing comparison, so the stored
    hash is never compared as plaintext.
    """

    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if user is None:
            # Same message whether the username or the password is wrong.
            raise serializers.ValidationError("Invalid username or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account is disabled.")

        refresh = RefreshToken.for_user(user)
        return {
            "user": user,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
