"""API views for authentication, user profiles and user search."""

from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import (
    LoginSerializer,
    ProfileSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
    UserSummarySerializer,
)
from .services import ImageUploadError, avatar_storage


def user_list_queryset(search_term=None):
    """Shared user-list query for both the list and the search endpoints."""
    queryset = User.objects.select_related("profile").order_by("username")
    if search_term:
        queryset = queryset.filter(username__icontains=search_term)
    return queryset


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — creates an account and returns JWTs."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """POST /api/auth/login/ — exchanges credentials for JWTs."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        return Response(
            {
                "user": UserSerializer(payload["user"]).data,
                "access": payload["access"],
                "refresh": payload["refresh"],
            }
        )


class LogoutView(APIView):
    """POST /api/auth/logout/ — blacklists the given refresh token."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": "refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Logged out successfully."})


class MeView(generics.RetrieveAPIView):
    """GET /api/auth/me/ — the authenticated user's auth-level details."""

    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class UserListView(generics.ListAPIView):
    """GET /api/users/ — paginated list of all users."""

    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return user_list_queryset()


class UserSearchView(generics.ListAPIView):
    """GET /api/users/search/?q=term — username search, case-insensitive.

    An absent or empty `q` behaves like the full list, which keeps the
    endpoint useful for "type-to-filter" client behavior.
    """

    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        term = self.request.query_params.get("q", "").strip()
        return user_list_queryset(search_term=term)


class UserDetailView(generics.RetrieveAPIView):
    """GET /api/users/{id}/ — one user's full profile with live counts."""

    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return User.objects.select_related("profile")


class OwnProfileView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/users/me/ — the authenticated user's own profile."""

    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return ProfileUpdateSerializer
        return ProfileSerializer

    def retrieve(self, request, *args, **kwargs):
        serializer = ProfileSerializer(request.user, context={"request": request})
        return Response(serializer.data)

    def partial_update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        profile = request.user.profile
        if "bio" in validated:
            profile.bio = validated["bio"]
        if "avatar" in validated:
            try:
                replaced_avatar_id = profile.avatar_public_id
                profile.avatar_public_id = avatar_storage.upload(validated["avatar"])
                avatar_storage.delete(replaced_avatar_id)
            except ImageUploadError as exc:
                return Response(
                    {"avatar": [str(exc)]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        profile.save()

        response_serializer = ProfileSerializer(request.user, context={"request": request})
        return Response(response_serializer.data)
