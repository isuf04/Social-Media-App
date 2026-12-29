"""Post views — CRUD, multiple images, likes, saves, comments, reports, explore, recently viewed."""

from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.email_service import send_new_comment_email, send_new_like_email
from accounts.models import RecentlyViewed
from accounts.permissions import IsCommentAuthorOrPostOwner, IsOwnerOrReadOnly
from accounts.services import post_image_storage
from follows.models import Follow
from notifications.services import NotificationService

from .models import Comment, Hashtag, Post, PostLike, Report, SavedPost
from .serializers import (
    CommentSerializer, CommentWriteSerializer,
    PostSerializer, PostWriteSerializer,
    ReplySerializer, ReportSerializer,
)


def annotate_posts(qs, user):
    return qs.annotate(
        like_count=Count("likes", distinct=True),
        comments_count=Count("comments", filter=Q(comments__parent__isnull=True), distinct=True),
        liked_by_me=Count("likes", filter=Q(likes__user=user), distinct=True),
        saved_by_me=Count("saves", filter=Q(saves__user=user), distinct=True),
    )


def post_qs(user):
    return annotate_posts(
        Post.objects.select_related("author", "author__profile")
        .prefetch_related("images", "hashtags"),
        user,
    )


# ── Posts ──────────────────────────────────────────────────────────────────

class PostListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser, FormParser]

    def get_queryset(self):
        return post_qs(self.request.user).order_by("-created_at")

    def get_serializer_class(self):
        return PostWriteSerializer if self.request.method == "POST" else PostSerializer

    def create(self, request, *args, **kwargs):
        serializer = PostWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return Response(PostSerializer(post, context={"request": request}).data, status=201)


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    parser_classes     = [MultiPartParser, FormParser]

    def get_queryset(self):
        return post_qs(self.request.user)

    def get_serializer_class(self):
        return PostWriteSerializer if self.request.method == "PATCH" else PostSerializer

    def retrieve(self, request, *args, **kwargs):
        post = self.get_object()
        # Track recently viewed
        RecentlyViewed.objects.update_or_create(user=request.user, post=post)
        return Response(PostSerializer(post, context={"request": request}).data)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = PostWriteSerializer(instance, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return Response(PostSerializer(post, context={"request": request}).data)

    def perform_destroy(self, instance):
        for img in instance.images.all():
            post_image_storage.delete(img.public_id)
        instance.delete()


class UserPostsView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return post_qs(self.request.user).filter(
            author_id=self.kwargs["user_id"]
        ).order_by("-created_at")


# ── Feed & Discover ────────────────────────────────────────────────────────

class FeedView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        followed = Follow.objects.filter(follower=user).values_list("followed_id", flat=True)
        return post_qs(user).filter(
            Q(author_id__in=followed) | Q(author=user)
        ).order_by("-created_at")


class ExploreView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        from datetime import timedelta
        week_ago = timezone.now() - timedelta(days=7)
        return annotate_posts(
            Post.objects.filter(created_at__gte=week_ago)
            .select_related("author", "author__profile")
            .prefetch_related("images", "hashtags"),
            self.request.user,
        ).order_by("-like_count", "-created_at")


class HashtagPostsView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return post_qs(self.request.user).filter(
            hashtags__name=self.kwargs["tag"].lower()
        ).order_by("-created_at")


class RecentlyViewedView(generics.ListAPIView):
    """GET /api/posts/recently-viewed/"""
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        viewed_ids = (
            RecentlyViewed.objects.filter(user=self.request.user)
            .order_by("-viewed_at")
            .values_list("post_id", flat=True)[:30]
        )
        posts = {p.pk: p for p in post_qs(self.request.user).filter(pk__in=viewed_ids)}
        return [posts[pid] for pid in viewed_ids if pid in posts]


# ── Likes ──────────────────────────────────────────────────────────────────

class PostLikeView(APIView):
    permission_classes = [IsAuthenticated]

    def get_post(self):
        return get_object_or_404(Post, pk=self.kwargs["pk"])

    def _payload(self, post, detail):
        return {"detail": detail, "like_count": PostLike.objects.filter(post=post).count()}

    def get(self, request, pk):
        post  = self.get_post()
        liked = PostLike.objects.filter(post=post, user=request.user).exists()
        return Response({"liked_by_me": liked})

    def post(self, request, pk):
        post = self.get_post()
        try:
            PostLike.objects.create(post=post, user=request.user)
        except IntegrityError:
            return Response({"detail": "Already liked."}, status=400)
        NotificationService.notify(post.author, request.user, "like", post=post)
        send_new_like_email(post.author, request.user, post)
        return Response(self._payload(post, "Post liked."), status=201)

    def delete(self, request, pk):
        post    = self.get_post()
        deleted, _ = PostLike.objects.filter(post=post, user=request.user).delete()
        if deleted == 0:
            return Response({"detail": "Not liked yet."}, status=400)
        NotificationService.remove(actor=request.user, verb="like", recipient=post.author, post=post)
        return Response(self._payload(post, "Post unliked."))


# ── Save ───────────────────────────────────────────────────────────────────

class PostSaveView(APIView):
    permission_classes = [IsAuthenticated]

    def get_post(self):
        return get_object_or_404(Post, pk=self.kwargs["pk"])

    def get(self, request, pk):
        post  = self.get_post()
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
        post    = self.get_post()
        deleted, _ = SavedPost.objects.filter(user=request.user, post=post).delete()
        if deleted == 0:
            return Response({"detail": "Not in saved."}, status=400)
        return Response({"detail": "Post unsaved."})


class SavedPostsView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        ids = SavedPost.objects.filter(user=self.request.user).values_list("post_id", flat=True)
        return post_qs(self.request.user).filter(pk__in=ids).order_by("-created_at")


# ── Comments ───────────────────────────────────────────────────────────────

class CommentListCreateView(generics.ListCreateAPIView):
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
        NotificationService.notify(comment.post.author, request.user, "comment", post=comment.post)
        send_new_comment_email(comment.post.author, request.user, comment.post, comment.content)
        if comment.parent and comment.parent.author != request.user:
            NotificationService.notify(comment.parent.author, request.user, "reply", post=comment.post)
        return Response(CommentSerializer(comment, context={"request": request}).data, status=201)


class CommentRepliesView(generics.ListAPIView):
    serializer_class   = ReplySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Comment.objects.filter(parent_id=self.kwargs["comment_id"])
            .select_related("author", "author__profile")
            .order_by("created_at")
        )


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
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


# ── Report / Content Moderation ────────────────────────────────────────────

class PostReportView(APIView):
    """POST /api/posts/{pk}/report/"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        serializer = ReportSerializer(
            data=request.data,
            context={"request": request, "post_id": post.pk}
        )
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save()
        except IntegrityError:
            return Response({"detail": "You already reported this post."}, status=400)
        return Response({"detail": "Report submitted. Our team will review it."}, status=201)
