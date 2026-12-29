"""API views for posts, likes, comments, saves, hashtags, explore."""

from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsCommentAuthorOrPostOwner, IsOwnerOrReadOnly
from accounts.services import post_image_storage
from follows.models import Follow
from notifications.services import NotificationService

from .models import Comment, Hashtag, Post, PostLike, SavedPost
from .serializers import (
    CommentSerializer,
    CommentWriteSerializer,
    PostSerializer,
    PostWriteSerializer,
    ReplySerializer,
)


def annotate_post_queryset(queryset, user):
    """Add like count, comment count, liked_by_me and saved_by_me in one query."""
    return queryset.annotate(
        like_count=Count("likes", distinct=True),
        comments_count=Count("comments", filter=Q(comments__parent__isnull=True), distinct=True),
        liked_by_me=Count("likes", filter=Q(likes__user=user), distinct=True),
        saved_by_me=Count("saves", filter=Q(saves__user=user), distinct=True),
    )


# ── Posts ─────────────────────────────────────────────────────────────────

class PostListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/posts/"""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return annotate_post_queryset(
            Post.objects.select_related("author", "author__profile", "image")
            .prefetch_related("hashtags")
            .order_by("-created_at"),
            self.request.user,
        )

    def get_serializer_class(self):
        return PostWriteSerializer if self.request.method == "POST" else PostSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return Response(
            PostSerializer(post, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/posts/{id}/"""
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        return annotate_post_queryset(
            Post.objects.select_related("author", "author__profile", "image")
            .prefetch_related("hashtags"),
            self.request.user,
        )

    def get_serializer_class(self):
        return PostWriteSerializer if self.request.method == "PATCH" else PostSerializer

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return Response(PostSerializer(post, context={"request": request}).data)

    def perform_destroy(self, instance):
        image = instance.get_image()
        public_id = image.public_id if image else None
        instance.delete()
        post_image_storage.delete(public_id)


class UserPostsView(generics.ListAPIView):
    """GET /api/users/{user_id}/posts/"""
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return annotate_post_queryset(
            Post.objects.filter(author_id=self.kwargs["user_id"])
            .select_related("author", "author__profile", "image")
            .prefetch_related("hashtags")
            .order_by("-created_at"),
            self.request.user,
        )


# ── Feed ──────────────────────────────────────────────────────────────────

class FeedView(generics.ListAPIView):
    """GET /api/feed/"""
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        followed_ids = Follow.objects.filter(follower=user).values_list("followed_id", flat=True)
        return annotate_post_queryset(
            Post.objects.filter(Q(author_id__in=followed_ids) | Q(author=user))
            .select_related("author", "author__profile", "image")
            .prefetch_related("hashtags")
            .order_by("-created_at"),
            user,
        )


# ── Explore ───────────────────────────────────────────────────────────────

class ExploreView(generics.ListAPIView):
    """GET /api/explore/ — most liked posts in the last 7 days."""
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        from django.utils import timezone
        from datetime import timedelta
        week_ago = timezone.now() - timedelta(days=7)
        return annotate_post_queryset(
            Post.objects.filter(created_at__gte=week_ago)
            .select_related("author", "author__profile", "image")
            .prefetch_related("hashtags")
            .order_by("-like_count", "-created_at"),
            self.request.user,
        )


class HashtagPostsView(generics.ListAPIView):
    """GET /api/hashtags/{tag}/posts/"""
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tag = self.kwargs["tag"].lower()
        return annotate_post_queryset(
            Post.objects.filter(hashtags__name=tag)
            .select_related("author", "author__profile", "image")
            .prefetch_related("hashtags")
            .order_by("-created_at"),
            self.request.user,
        )


# ── Likes ─────────────────────────────────────────────────────────────────

class PostLikeView(APIView):
    """POST/DELETE/GET /api/posts/{pk}/like/"""
    permission_classes = [IsAuthenticated]

    def get_post(self):
        return get_object_or_404(Post, pk=self.kwargs["pk"])

    def _payload(self, post, detail):
        return {"detail": detail, "like_count": PostLike.objects.filter(post=post).count()}

    def get(self, request, pk):
        post = self.get_post()
        liked = PostLike.objects.filter(post=post, user=request.user).exists()
        return Response({"liked_by_me": liked})

    def post(self, request, pk):
        post = self.get_post()
        try:
            PostLike.objects.create(post=post, user=request.user)
        except IntegrityError:
            return Response({"detail": "You have already liked this post."}, status=400)
        NotificationService.notify(post.author, request.user, "like", post=post)
        return Response(self._payload(post, "Post liked."), status=201)

    def delete(self, request, pk):
        post = self.get_post()
        deleted, _ = PostLike.objects.filter(post=post, user=request.user).delete()
        if deleted == 0:
            return Response({"detail": "You have not liked this post yet."}, status=400)
        NotificationService.remove(actor=request.user, verb="like", recipient=post.author, post=post)
        return Response(self._payload(post, "Post unliked."))


# ── Save / Bookmark ───────────────────────────────────────────────────────

class PostSaveView(APIView):
    """POST/DELETE/GET /api/posts/{pk}/save/"""
    permission_classes = [IsAuthenticated]

    def get_post(self):
        return get_object_or_404(Post, pk=self.kwargs["pk"])

    def get(self, request, pk):
        post = self.get_post()
        saved = SavedPost.objects.filter(user=request.user, post=post).exists()
        return Response({"saved_by_me": saved})

    def post(self, request, pk):
        post = self.get_post()
        try:
            SavedPost.objects.create(user=request.user, post=post)
        except IntegrityError:
            return Response({"detail": "Already saved."}, status=400)
        return Response({"detail": "Post saved."}, status=201)

    def delete(self, request, pk):
        post = self.get_post()
        deleted, _ = SavedPost.objects.filter(user=request.user, post=post).delete()
        if deleted == 0:
            return Response({"detail": "Post not in saved."}, status=400)
        return Response({"detail": "Post unsaved."})


class SavedPostsView(generics.ListAPIView):
    """GET /api/posts/saved/"""
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        saved_ids = SavedPost.objects.filter(user=self.request.user).values_list("post_id", flat=True)
        return annotate_post_queryset(
            Post.objects.filter(pk__in=saved_ids)
            .select_related("author", "author__profile", "image")
            .prefetch_related("hashtags")
            .order_by("-saves__created_at"),
            self.request.user,
        )


# ── Comments ──────────────────────────────────────────────────────────────

class CommentListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/posts/{post_id}/comments/"""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Comment.objects.filter(post_id=self.kwargs["post_id"], parent__isnull=True)
            .select_related("author", "author__profile")
            .prefetch_related("replies__author", "replies__author__profile")
            .order_by("created_at")
        )

    def get_serializer_class(self):
        return CommentWriteSerializer if self.request.method == "POST" else CommentSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["post_id"] = self.kwargs["post_id"]
        return ctx

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        # Notify post author
        NotificationService.notify(comment.post.author, request.user, "comment", post=comment.post)
        # If replying, also notify the parent comment author
        if comment.parent and comment.parent.author != request.user:
            NotificationService.notify(comment.parent.author, request.user, "reply", post=comment.post)
        return Response(
            CommentSerializer(comment, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class CommentRepliesView(generics.ListAPIView):
    """GET /api/comments/{comment_id}/replies/"""
    serializer_class = ReplySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Comment.objects.filter(parent_id=self.kwargs["comment_id"])
            .select_related("author", "author__profile")
            .order_by("created_at")
        )


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/comments/{id}/"""
    permission_classes = [IsAuthenticated, IsCommentAuthorOrPostOwner]

    def get_queryset(self):
        return Comment.objects.select_related("author", "author__profile", "post")

    def get_serializer_class(self):
        return CommentWriteSerializer if self.request.method == "PATCH" else CommentSerializer

    def perform_destroy(self, instance):
        NotificationService.remove(
            actor=instance.author, verb="comment",
            recipient=instance.post.author, post=instance.post,
        )
        instance.delete()
