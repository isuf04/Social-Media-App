"""API views for authentication, profiles, password change, block."""

from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Block, User
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    ProfileSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
    UserSummarySerializer,
)
from .services import ImageUploadError, avatar_storage


def user_list_queryset(search_term=None):
    queryset = User.objects.select_related("profile").order_by("username")
    if search_term:
        queryset = queryset.filter(username__icontains=search_term)
    return queryset


# ── Auth ──────────────────────────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {"user": UserSerializer(user).data,
             "access": str(refresh.access_token),
             "refresh": str(refresh)},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        return Response({
            "user": UserSerializer(payload["user"]).data,
            "access": payload["access"],
            "refresh": payload["refresh"],
        })


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response({"detail": "refresh token is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response({"detail": "Invalid or expired refresh token."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"detail": "Logged out successfully."})


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    """POST /api/auth/change-password/"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save()
        return Response({"detail": "Password changed successfully."})


class DeleteAccountView(APIView):
    """DELETE /api/auth/delete-account/"""
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        user = request.user
        user.delete()
        return Response({"detail": "Account deleted."}, status=status.HTTP_204_NO_CONTENT)


# ── Profiles ──────────────────────────────────────────────────────────────

class UserListView(generics.ListAPIView):
    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return user_list_queryset()


class UserSearchView(generics.ListAPIView):
    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        term = self.request.query_params.get("q", "").strip()
        return user_list_queryset(search_term=term)


class UserDetailView(generics.RetrieveAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return User.objects.select_related("profile")


class OwnProfileView(generics.RetrieveUpdateAPIView):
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
        if "website" in validated:
            profile.website = validated["website"]
        if "avatar" in validated:
            try:
                replaced = profile.avatar_public_id
                profile.avatar_public_id = avatar_storage.upload(validated["avatar"])
                avatar_storage.delete(replaced)
            except ImageUploadError as exc:
                return Response({"avatar": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        profile.save()

        return Response(ProfileSerializer(request.user, context={"request": request}).data)


# ── Block ─────────────────────────────────────────────────────────────────

class BlockView(APIView):
    """POST/DELETE/GET /api/users/{user_id}/block/"""
    permission_classes = [IsAuthenticated]

    def get_target(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None

    def get(self, request, user_id):
        target = self.get_target(user_id)
        if not target:
            return Response({"detail": "User not found."}, status=404)
        blocked = Block.objects.filter(blocker=request.user, blocked=target).exists()
        return Response({"is_blocked": blocked})

    def post(self, request, user_id):
        target = self.get_target(user_id)
        if not target:
            return Response({"detail": "User not found."}, status=404)
        if target == request.user:
            return Response({"detail": "Cannot block yourself."}, status=400)
        _, created = Block.objects.get_or_create(blocker=request.user, blocked=target)
        if not created:
            return Response({"detail": "Already blocked."}, status=400)
        # Also unfollow if following
        from follows.models import Follow
        Follow.objects.filter(follower=request.user, followed=target).delete()
        Follow.objects.filter(follower=target, followed=request.user).delete()
        return Response({"detail": "User blocked."}, status=201)

    def delete(self, request, user_id):
        target = self.get_target(user_id)
        if not target:
            return Response({"detail": "User not found."}, status=404)
        deleted, _ = Block.objects.filter(blocker=request.user, blocked=target).delete()
        if deleted == 0:
            return Response({"detail": "Not blocked."}, status=400)
        return Response({"detail": "User unblocked."})
