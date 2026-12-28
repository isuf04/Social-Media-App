"""API views for the posts app (posts, images, likes, comments)."""

from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsCommentAuthorOrPostOwner, IsOwnerOrReadOnly
from accounts.services import post_image_storage

from .models import Comment, Post, PostLike
from .serializers import (
    CommentSerializer,
    CommentWriteSerializer,
    PostSerializer,
    PostWriteSerializer,
)


def annotate_post_queryset(queryset, user):
    """Adds page-wide like counts and viewer-liked flags in the same query."""
    return queryset.annotate(
        like_count=Count("likes", distinct=True),
        liked_by_me=Count("likes", filter=Q(likes__user=user), distinct=True),
    )


class PostListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/posts/ — every post, newest first; or create one."""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return annotate_post_queryset(
            Post.objects.select_related("author", "author__profile", "image")
            .order_by("-created_at"),
            self.request.user,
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
        return annotate_post_queryset(
            Post.objects.select_related("author", "author__profile", "image"),
            self.request.user,
        )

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


class UserPostsView(generics.ListAPIView):
    """GET /api/users/{user_id}/posts/ — one user's posts, newest first."""

    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return annotate_post_queryset(
            Post.objects.filter(author_id=self.kwargs["user_id"])
            .select_related("author", "author__profile", "image")
            .order_by("-created_at"),
            self.request.user,
        )


class PostLikeView(APIView):
    """POST/DELETE/GET /api/posts/{id}/like/ — like, unlike, and status.

    Duplicate likes are impossible at the storage layer thanks to the
    uq_likes_user_post unique constraint; this view converts the database
    error into a clean 400 response instead of a server error.
    """

    permission_classes = [IsAuthenticated]

    def _post(self, kwargs):
        return get_object_or_404(Post, pk=kwargs["pk"])

    def _payload(self, post, detail):
        return {
            "detail": detail,
            "like_count": PostLike.objects.filter(post=post).count(),
        }

    def get(self, request, pk):
        post = self._post(kwargs={"pk": pk})
        liked = PostLike.objects.filter(post=post, user=request.user).exists()
        return Response({"liked_by_me": liked})

    def post(self, request, pk):
        post = self._post(kwargs={"pk": pk})
        try:
            PostLike.objects.create(post=post, user=request.user)
        except IntegrityError:
            return Response(
                {"detail": "You have already liked this post."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            self._payload(post, "Post liked."), status=status.HTTP_201_CREATED
        )

    def delete(self, request, pk):
        post = self._post(kwargs={"pk": pk})
        deleted_count, _ = PostLike.objects.filter(
            post=post, user=request.user
        ).delete()
        if deleted_count == 0:
            return Response(
                {"detail": "You have not liked this post yet."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(self._payload(post, "Post unliked."))


class CommentListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/posts/{post_id}/comments/ — thread for one post."""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Comment.objects.filter(post_id=self.kwargs["post_id"])
            .select_related("author", "author__profile", "post")
            .order_by("created_at")
        )

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CommentWriteSerializer
        return CommentSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["post_id"] = self.kwargs["post_id"]
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        return Response(
            CommentSerializer(comment, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/comments/{id}/ — owner-restricted management."""

    permission_classes = [IsAuthenticated, IsCommentAuthorOrPostOwner]

    def get_queryset(self):
        return Comment.objects.select_related("author", "author__profile", "post")

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return CommentWriteSerializer
        return CommentSerializer
