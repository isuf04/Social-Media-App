"""Routes for posts, likes, saves, comments, explore, hashtags."""

from django.urls import path

from .views import (
    CommentDetailView,
    CommentListCreateView,
    CommentRepliesView,
    ExploreView,
    FeedView,
    HashtagPostsView,
    PostDetailView,
    PostLikeView,
    PostListCreateView,
    PostSaveView,
    SavedPostsView,
    UserPostsView,
)

urlpatterns = [
    # Feed & Explore
    path("feed/", FeedView.as_view(), name="feed"),
    path("explore/", ExploreView.as_view(), name="explore"),

    # Posts
    path("posts/", PostListCreateView.as_view(), name="post-list-create"),
    path("posts/saved/", SavedPostsView.as_view(), name="saved-posts"),
    path("posts/<int:pk>/", PostDetailView.as_view(), name="post-detail"),
    path("posts/<int:pk>/like/", PostLikeView.as_view(), name="post-like"),
    path("posts/<int:pk>/save/", PostSaveView.as_view(), name="post-save"),

    # Comments
    path("posts/<int:post_id>/comments/", CommentListCreateView.as_view(), name="post-comments"),
    path("comments/<int:pk>/", CommentDetailView.as_view(), name="comment-detail"),
    path("comments/<int:comment_id>/replies/", CommentRepliesView.as_view(), name="comment-replies"),

    # User posts & Hashtags
    path("users/<int:user_id>/posts/", UserPostsView.as_view(), name="user-posts"),
    path("hashtags/<str:tag>/posts/", HashtagPostsView.as_view(), name="hashtag-posts"),
]
