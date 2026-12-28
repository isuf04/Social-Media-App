"""API views for the posts app."""

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsOwnerOrReadOnly
from accounts.services import post_image_storage

from .models import Post
from .serializers import PostSerializer, PostWriteSerializer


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


class PostListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/posts/ — every post, newest first; or create one."""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # One query for the list: post + author + profile + image are all
        # joined server-side, so no per-row lookups occur in the serializer.
        return (
            Post.objects.select_related("author", "author__profile", "image")
            .order_by("-created_at")
        )

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PostWriteSerializer
        return PostSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return Response(
            PostSerializer(post, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/posts/{id}/ — one post, owner-restricted writes."""

    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        return Post.objects.select_related("author", "author__profile", "image")

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return PostWriteSerializer
        return PostSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", True)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return Response(PostSerializer(post, context={"request": request}).data)

    def perform_destroy(self, instance):
        image = instance.get_image()
        image_public_id = image.public_id if image is not None else None
        # Deleting the post cascades to its image row, likes and comments.
        instance.delete()
        # Best-effort remote cleanup after the database change is committed.
        post_image_storage.delete(image_public_id)
