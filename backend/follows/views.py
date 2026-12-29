"""Follow system views — follow, unfollow, follow requests, suggestions."""

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.email_service import send_follow_request_email, send_new_follower_email
from accounts.models import User
from accounts.serializers import UserSummarySerializer
from notifications.services import NotificationService

from .models import Follow, FollowRequest


class FollowToggleView(APIView):
    """POST/DELETE/GET /api/users/{user_id}/follow/

    Public account  → instant follow.
    Private account → creates a FollowRequest (pending approval).
    """
    permission_classes = [IsAuthenticated]

    def _target(self, user_id):
        return get_object_or_404(User, pk=user_id)

    def get(self, request, user_id):
        target = self._target(user_id)
        following = Follow.objects.filter(follower=request.user, followed=target).exists()
        pending   = FollowRequest.objects.filter(
            sender=request.user, receiver=target, status="pending"
        ).exists()
        return Response({"is_following": following, "request_pending": pending})

    def post(self, request, user_id):
        target = self._target(user_id)
        if target == request.user:
            return Response({"detail": "You cannot follow yourself."}, status=400)

        # Already following?
        if Follow.objects.filter(follower=request.user, followed=target).exists():
            return Response({"detail": "You already follow this user."}, status=400)

        # Private account → send a follow request
        if target.profile.is_private:
            _, created = FollowRequest.objects.get_or_create(
                sender=request.user, receiver=target,
                defaults={"status": "pending"}
            )
            if not created:
                return Response({"detail": "Follow request already sent."}, status=400)
            send_follow_request_email(target, request.user)
            return Response({"detail": "Follow request sent.", "request_pending": True}, status=201)

        # Public account → follow directly
        Follow.objects.get_or_create(follower=request.user, followed=target)
        NotificationService.notify(target, request.user, "follow")
        send_new_follower_email(target, request.user)
        return Response({
            "detail": "User followed.",
            "is_following": True,
            "followers_count": Follow.objects.filter(followed=target).count(),
        }, status=201)

    def delete(self, request, user_id):
        target = self._target(user_id)
        # Cancel a pending request if it exists
        FollowRequest.objects.filter(sender=request.user, receiver=target, status="pending").delete()
        deleted, _ = Follow.objects.filter(follower=request.user, followed=target).delete()
        if deleted == 0:
            return Response({"detail": "You do not follow this user."}, status=400)
        NotificationService.remove(actor=request.user, verb="follow", recipient=target)
        return Response({
            "detail": "User unfollowed.",
            "followers_count": Follow.objects.filter(followed=target).count(),
        })


class FollowRequestListView(generics.ListAPIView):
    """GET /api/follow-requests/ — pending requests for the current user."""
    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        ids = FollowRequest.objects.filter(
            receiver=self.request.user, status="pending"
        ).values_list("sender_id", flat=True)
        return User.objects.filter(pk__in=ids).select_related("profile")

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True)
        # Include request id for approve/reject
        requests = FollowRequest.objects.filter(
            receiver=request.user, status="pending"
        ).select_related("sender")
        data = []
        for req in requests:
            user_data = UserSummarySerializer(req.sender, context={"request": request}).data
            user_data["request_id"] = req.id
            data.append(user_data)
        return Response({"count": len(data), "results": data})


class FollowRequestActionView(APIView):
    """PATCH /api/follow-requests/{request_id}/accept|reject/"""
    permission_classes = [IsAuthenticated]

    def patch(self, request, request_id, action):
        req = get_object_or_404(
            FollowRequest, pk=request_id, receiver=request.user, status="pending"
        )
        if action == "accept":
            req.status = "accepted"
            req.save()
            Follow.objects.get_or_create(follower=req.sender, followed=request.user)
            NotificationService.notify(req.sender, request.user, "follow")
            return Response({"detail": f"{req.sender.username}'s request accepted."})
        elif action == "reject":
            req.status = "rejected"
            req.save()
            return Response({"detail": f"{req.sender.username}'s request rejected."})
        return Response({"detail": "Invalid action."}, status=400)


class UserSuggestionsView(generics.ListAPIView):
    """GET /api/users/suggestions/ — users you don't follow yet.

    Logic: people followed by people you follow (friends-of-friends),
    excluding yourself and people you already follow.
    """
    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        # People I already follow
        following_ids = Follow.objects.filter(follower=user).values_list("followed_id", flat=True)
        # People my followings follow (friends of friends)
        suggested_ids = (
            Follow.objects.filter(follower_id__in=following_ids)
            .exclude(followed_id__in=following_ids)
            .exclude(followed=user)
            .values_list("followed_id", flat=True)
            .distinct()[:20]
        )
        # If not enough, fill with popular users
        if len(suggested_ids) < 5:
            from django.db.models import Count
            suggested_ids = (
                User.objects.exclude(pk=user.pk)
                .exclude(pk__in=following_ids)
                .annotate(follower_count=Count("incoming_follows"))
                .order_by("-follower_count")
                .values_list("pk", flat=True)[:20]
            )
        return User.objects.filter(pk__in=suggested_ids).select_related("profile")


class FollowersListView(generics.ListAPIView):
    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        target = get_object_or_404(User, pk=self.kwargs["user_id"])
        return (
            User.objects.filter(outgoing_follows__followed=target)
            .select_related("profile")
            .order_by("username")
        )


class FollowingListView(generics.ListAPIView):
    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        target = get_object_or_404(User, pk=self.kwargs["user_id"])
        return (
            User.objects.filter(incoming_follows__follower=target)
            .select_related("profile")
            .order_by("username")
        )
