"""API views for the notifications app."""

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer


class NotificationListView(generics.ListAPIView):
    """GET /api/notifications/ — the authenticated user's own events.

    The queryset is filtered by recipient=request.user, so privacy holds by
    construction: another user's notification id is simply never reachable.
    """

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Notification.objects.filter(recipient=self.request.user)
            .select_related("actor", "actor__profile", "post")
            .prefetch_related("post__images")
            .order_by("-created_at")
        )


class NotificationMarkReadView(APIView):
    """PATCH /api/notifications/{id}/read/ — flag one event as read."""

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        notification = get_object_or_404(
            Notification, pk=pk, recipient=request.user
        )
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(
            NotificationSerializer(notification, context={"request": request}).data
        )
