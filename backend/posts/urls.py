"""Routes for post, like and comment endpoints."""

from django.urls import path

from .views import (
    CommentDetailView,
    CommentListCreateView,
    FeedView,
    PostDetailView,
    PostLikeView,
    PostListCreateView,
    UserPostsView,
)

urlpatterns = [
    path("feed/", FeedView.as_view(), name="feed"),
    path("posts/", PostListCreateView.as_view(), name="post-list-create"),
    path("posts/<int:pk>/", PostDetailView.as_view(), name="post-detail"),
    path("posts/<int:pk>/like/", PostLikeView.as_view(), name="post-like"),
    path(
        "posts/<int:post_id>/comments/",
        CommentListCreateView.as_view(),
        name="post-comments",
    ),
    path("comments/<int:pk>/", CommentDetailView.as_view(), name="comment-detail"),
    path("users/<int:user_id>/posts/", UserPostsView.as_view(), name="user-posts"),
]
