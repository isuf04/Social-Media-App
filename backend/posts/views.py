"""API views for the posts app."""

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Post
from .serializers import PostSerializer


class UserPostsView(generics.ListAPIView):
    """GET /api/users/{user_id}/posts/ — one user's posts, newest first."""

    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Post.objects.filter(author_id=self.kwargs["user_id"])
            .select_related("author", "author__profile", "image")
            .order_by("-created_at")
        )
