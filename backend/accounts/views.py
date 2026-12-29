"""Accounts views — auth, profiles, 2FA, mute, online status, block."""

from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Block, MutedUser, RecentlyViewed, User
from .serializers import (
    ChangePasswordSerializer, LoginSerializer, ProfileSerializer,
    ProfileUpdateSerializer, RegisterSerializer,
    UserSerializer, UserSummarySerializer,
)
from .services import ImageUploadError, avatar_storage
from .two_factor import generate_qr_base64, generate_totp_secret, verify_totp


def user_list_queryset(search_term=None):
    qs = User.objects.select_related("profile").order_by("username")
    if search_term:
        qs = qs.filter(username__icontains=search_term)
    return qs


# ── Auth ───────────────────────────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    serializer_class   = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user    = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            "user":    UserSerializer(user).data,
            "access":  str(refresh.access_token),
            "refresh": str(refresh),
        }, status=201)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        user    = payload["user"]

        # 2FA check
        if user.profile.totp_enabled:
            code = request.data.get("totp_code", "")
            if not code:
                return Response({"detail": "2FA code required.", "require_2fa": True}, status=200)
            if not verify_totp(user.profile.totp_secret, str(code)):
                return Response({"detail": "Invalid 2FA code."}, status=400)

        # Mark online
        user.profile.is_online  = True
        user.profile.last_seen  = timezone.now()
        user.profile.save(update_fields=["is_online", "last_seen"])

        return Response({
            "user":    UserSerializer(user).data,
            "access":  payload["access"],
            "refresh": payload["refresh"],
        })


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Mark offline
        request.user.profile.is_online = False
        request.user.profile.last_seen = timezone.now()
        request.user.profile.save(update_fields=["is_online", "last_seen"])

        token = request.data.get("refresh")
        if not token:
            return Response({"detail": "refresh token required."}, status=400)
        try:
            RefreshToken(token).blacklist()
        except TokenError:
            return Response({"detail": "Invalid token."}, status=400)
        return Response({"detail": "Logged out."})


class MeView(generics.RetrieveAPIView):
    serializer_class   = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save()
        return Response({"detail": "Password changed."})


class DeleteAccountView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        request.user.delete()
        return Response({"detail": "Account deleted."}, status=204)


# ── 2FA ────────────────────────────────────────────────────────────────────

class TwoFASetupView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = request.user.profile
        if not profile.totp_secret:
            profile.totp_secret = generate_totp_secret()
            profile.save(update_fields=["totp_secret"])
        qr = generate_qr_base64(profile.totp_secret, request.user.username)
        return Response({"qr_code": f"data:image/png;base64,{qr}", "secret": profile.totp_secret})

    def post(self, request):
        code    = request.data.get("code", "")
        profile = request.user.profile
        if not profile.totp_secret:
            return Response({"detail": "Start setup first."}, status=400)
        if not verify_totp(profile.totp_secret, str(code)):
            return Response({"detail": "Invalid code."}, status=400)
        profile.totp_enabled = True
        profile.save(update_fields=["totp_enabled"])
        return Response({"detail": "2FA enabled!"})


class TwoFADisableView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        code    = request.data.get("code", "")
        profile = request.user.profile
        if not profile.totp_enabled:
            return Response({"detail": "2FA not enabled."}, status=400)
        if not verify_totp(profile.totp_secret, str(code)):
            return Response({"detail": "Invalid code."}, status=400)
        profile.totp_enabled = False
        profile.totp_secret  = ""
        profile.save(update_fields=["totp_enabled", "totp_secret"])
        return Response({"detail": "2FA disabled."})


# ── Profiles ───────────────────────────────────────────────────────────────

class UserListView(generics.ListAPIView):
    serializer_class   = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return user_list_queryset()


class UserSearchView(generics.ListAPIView):
    serializer_class   = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return user_list_queryset(self.request.query_params.get("q", "").strip())


class UserDetailView(generics.RetrieveAPIView):
    serializer_class   = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return User.objects.select_related("profile")


class OwnProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        return ProfileUpdateSerializer if self.request.method == "PATCH" else ProfileSerializer

    def retrieve(self, request, *args, **kwargs):
        return Response(ProfileSerializer(request.user, context={"request": request}).data)

    def partial_update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        v = serializer.validated_data
        profile = request.user.profile

        if "bio"        in v: profile.bio        = v["bio"]
        if "website"    in v: profile.website     = v["website"]
        if "is_private" in v: profile.is_private  = v["is_private"]
        if "avatar" in v:
            try:
                old = profile.avatar_public_id
                profile.avatar_public_id = avatar_storage.upload(v["avatar"])
                avatar_storage.delete(old)
            except ImageUploadError as exc:
                return Response({"avatar": [str(exc)]}, status=400)
        profile.save()
        return Response(ProfileSerializer(request.user, context={"request": request}).data)


# ── Block ──────────────────────────────────────────────────────────────────

class BlockView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, uid):
        try: return User.objects.get(pk=uid)
        except User.DoesNotExist: return None

    def get(self, request, user_id):
        t = self._get(user_id)
        if not t: return Response({"detail": "Not found."}, status=404)
        return Response({"is_blocked": Block.objects.filter(blocker=request.user, blocked=t).exists()})

    def post(self, request, user_id):
        t = self._get(user_id)
        if not t: return Response({"detail": "Not found."}, status=404)
        if t == request.user: return Response({"detail": "Cannot block yourself."}, status=400)
        _, created = Block.objects.get_or_create(blocker=request.user, blocked=t)
        if not created: return Response({"detail": "Already blocked."}, status=400)
        from follows.models import Follow
        Follow.objects.filter(follower=request.user, followed=t).delete()
        Follow.objects.filter(follower=t, followed=request.user).delete()
        return Response({"detail": "Blocked."}, status=201)

    def delete(self, request, user_id):
        t = self._get(user_id)
        if not t: return Response({"detail": "Not found."}, status=404)
        d, _ = Block.objects.filter(blocker=request.user, blocked=t).delete()
        if d == 0: return Response({"detail": "Not blocked."}, status=400)
        return Response({"detail": "Unblocked."})


# ── Mute ───────────────────────────────────────────────────────────────────

class MuteView(APIView):
    """POST/DELETE/GET /api/users/{user_id}/mute/"""
    permission_classes = [IsAuthenticated]

    def _get(self, uid):
        try: return User.objects.get(pk=uid)
        except User.DoesNotExist: return None

    def get(self, request, user_id):
        t = self._get(user_id)
        if not t: return Response({"detail": "Not found."}, status=404)
        return Response({"is_muted": MutedUser.objects.filter(muter=request.user, muted=t).exists()})

    def post(self, request, user_id):
        t = self._get(user_id)
        if not t: return Response({"detail": "Not found."}, status=404)
        if t == request.user: return Response({"detail": "Cannot mute yourself."}, status=400)
        _, created = MutedUser.objects.get_or_create(muter=request.user, muted=t)
        if not created: return Response({"detail": "Already muted."}, status=400)
        return Response({"detail": f"{t.username} muted. Their posts won't appear in your feed."}, status=201)

    def delete(self, request, user_id):
        t = self._get(user_id)
        if not t: return Response({"detail": "Not found."}, status=404)
        d, _ = MutedUser.objects.filter(muter=request.user, muted=t).delete()
        if d == 0: return Response({"detail": "Not muted."}, status=400)
        return Response({"detail": f"{t.username} unmuted."})


# ── Recently Viewed ────────────────────────────────────────────────────────

class ClearRecentlyViewedView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        RecentlyViewed.objects.filter(user=request.user).delete()
        return Response({"detail": "Cleared."})
