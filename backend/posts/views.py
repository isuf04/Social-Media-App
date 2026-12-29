"""Post views — all features including pin, views, comment likes, mute."""

from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.email_service import send_new_comment_email, send_new_like_email
from accounts.models import MutedUser, RecentlyViewed
from accounts.permissions import IsCommentAuthorOrPostOwner, IsOwnerOrReadOnly
from accounts.services import post_image_storage
from follows.models import Follow
from notifications.services import NotificationService

from .models import Comment, CommentLike, Post, PostLike, Report, SavedPost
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


# ── Posts ─────────────────────────────────────────────────────────────────

class PostListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    # JSON keeps caption-only creates/edits working; multipart carries images.
    parser_classes     = [MultiPartParser, FormParser, JSONParser]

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
    parser_classes     = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return post_qs(self.request.user)

    def get_serializer_class(self):
        return PostWriteSerializer if self.request.method == "PATCH" else PostSerializer

    def retrieve(self, request, *args, **kwargs):
        post = self.get_object()
        # Track unique views
        post.increment_views(request.user)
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


class PinPostView(APIView):
    """POST /api/posts/{pk}/pin/ — pin or unpin a post on your profile."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk, author=request.user)
        # Unpin any existing pinned post first
        Post.objects.filter(author=request.user, is_pinned=True).update(is_pinned=False)
        post.is_pinned = True
        post.save(update_fields=["is_pinned"])
        return Response({"detail": "Post pinned.", "is_pinned": True})

    def delete(self, request, pk):
        post = get_object_or_404(Post, pk=pk, author=request.user)
        post.is_pinned = False
        post.save(update_fields=["is_pinned"])
        return Response({"detail": "Post unpinned.", "is_pinned": False})


class UserPostsView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Pinned post appears first, then rest by date
        from django.db.models import Case, When, IntegerField
        return annotate_posts(
            Post.objects.filter(author_id=self.kwargs["user_id"])
            .select_related("author", "author__profile")
            .prefetch_related("images", "hashtags")
            .annotate(pin_order=Case(When(is_pinned=True, then=0), default=1, output_field=IntegerField()))
            .order_by("pin_order", "-created_at"),
            self.request.user,
        )


# ── Feed ──────────────────────────────────────────────────────────────────

class FeedView(generics.ListAPIView):
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        # Exclude muted users from feed. Subquery querysets (not evaluated
        # lists) keep the followed/muted lookups inside the main SQL query
        # instead of spending two extra round trips per feed page.
        muted_ids = MutedUser.objects.filter(muter=user).values("muted_id")
        followed  = Follow.objects.filter(follower=user).values("followed_id")
        return annotate_posts(
            Post.objects.filter(Q(author_id__in=followed) | Q(author=user))
            .exclude(author_id__in=muted_ids)
            .select_related("author", "author__profile")
            .prefetch_related("images", "hashtags")
            .order_by("-created_at"),
            user,
        )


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
    serializer_class   = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        ids = (
            RecentlyViewed.objects.filter(user=self.request.user)
            .order_by("-viewed_at")
            .values_list("post_id", flat=True)[:30]
        )
        posts = {p.pk: p for p in post_qs(self.request.user).filter(pk__in=ids)}
        return [posts[pid] for pid in ids if pid in posts]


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
            return Response({"detail": "Not liked."}, status=400)
        NotificationService.remove(actor=request.user, verb="like", recipient=post.author, post=post)
        return Response(self._payload(post, "Post unliked."))


# ── Comment Likes ──────────────────────────────────────────────────────────

class CommentLikeView(APIView):
    """POST/DELETE /api/comments/{pk}/like/"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        comment = get_object_or_404(Comment, pk=pk)
        try:
            CommentLike.objects.create(user=request.user, comment=comment)
        except IntegrityError:
            return Response({"detail": "Already liked."}, status=400)
        return Response({"detail": "Comment liked.", "like_count": comment.likes.count()}, status=201)

    def delete(self, request, pk):
        comment = get_object_or_404(Comment, pk=pk)
        deleted, _ = CommentLike.objects.filter(user=request.user, comment=comment).delete()
        if deleted == 0:
            return Response({"detail": "Not liked."}, status=400)
        return Response({"detail": "Comment unliked.", "like_count": comment.likes.count()})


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
        return Response({"detail": "Saved."}, status=201)

    def delete(self, request, pk):
        post    = self.get_post()
        deleted, _ = SavedPost.objects.filter(user=request.user, post=post).delete()
        if deleted == 0:
            return Response({"detail": "Not saved."}, status=400)
        return Response({"detail": "Unsaved."})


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


# ── Report ─────────────────────────────────────────────────────────────────

class PostReportView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        serializer = ReportSerializer(data=request.data, context={"request": request, "post_id": post.pk})
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save()
        except IntegrityError:
            return Response({"detail": "Already reported."}, status=400)
        return Response({"detail": "Report submitted."}, status=201)
