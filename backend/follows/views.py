"""API views for the follow system."""

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import UserSummarySerializer
from notifications.services import NotificationService

from .models import Follow


class FollowToggleView(APIView):
    """GET/POST/DELETE /api/users/{user_id}/follow/.

    Uniqueness of a follow pair is guaranteed by the uq_follows_pair
    constraint at the database layer; the view converts duplicates and
    missing rows into clean 400 responses. Self-follows are rejected before
    the database's own check constraint ever fires.
    """

    permission_classes = [IsAuthenticated]

    def _target(self, user_id):
        return get_object_or_404(User, pk=user_id)

    def get(self, request, user_id):
        target = self._target(user_id)
        following = Follow.objects.filter(
            follower=request.user, followed=target
        ).exists()
        return Response({"is_following": following})

    def post(self, request, user_id):
        target = self._target(user_id)
        if target == request.user:
            return Response(
                {"detail": "You cannot follow yourself."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        _, created = Follow.objects.get_or_create(
            follower=request.user, followed=target
        )
        if not created:
            return Response(
                {"detail": "You already follow this user."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        NotificationService.notify(target, request.user, "follow")
        return Response(
            {
                "detail": "User followed.",
                "followers_count": Follow.objects.filter(followed=target).count(),
            },
            status=status.HTTP_201_CREATED,
        )

    def delete(self, request, user_id):
        target = self._target(user_id)
        deleted_count, _ = Follow.objects.filter(
            follower=request.user, followed=target
        ).delete()
        if deleted_count == 0:
            return Response(
                {"detail": "You do not follow this user."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        NotificationService.remove(actor=request.user, verb="follow", recipient=target)
        return Response(
            {
                "detail": "User unfollowed.",
                "followers_count": Follow.objects.filter(followed=target).count(),
            }
        )


class FollowersListView(generics.ListAPIView):
    """GET /api/users/{user_id}/followers/ — users following this user."""

    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        target = get_object_or_404(User, pk=self.kwargs["user_id"])
        # Users whose outgoing follow points at the target user.
        return (
            User.objects.filter(outgoing_follows__followed=target)
            .select_related("profile")
            .order_by("username")
        )


class FollowingListView(generics.ListAPIView):
    """GET /api/users/{user_id}/following/ — users this user follows."""

    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        target = get_object_or_404(User, pk=self.kwargs["user_id"])
        # Users receiving one of the target user's outgoing follows.
        return (
            User.objects.filter(incoming_follows__follower=target)
            .select_related("profile")
            .order_by("username")
        )
