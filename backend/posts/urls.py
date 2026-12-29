from django.urls import path
from .views import (
    CommentDetailView, CommentLikeView, CommentListCreateView,
    CommentRepliesView, ExploreView, FeedView, HashtagPostsView,
    PinPostView, PostDetailView, PostLikeView, PostListCreateView,
    PostReportView, PostSaveView, RecentlyViewedView,
    SavedPostsView, UserPostsView,
)

urlpatterns = [
    path("feed/",                              FeedView.as_view(),              name="feed"),
    path("explore/",                           ExploreView.as_view(),           name="explore"),
    path("posts/",                             PostListCreateView.as_view(),    name="post-list-create"),
    path("posts/saved/",                       SavedPostsView.as_view(),        name="saved-posts"),
    path("posts/recently-viewed/",             RecentlyViewedView.as_view(),    name="recently-viewed"),
    path("posts/<int:pk>/",                    PostDetailView.as_view(),        name="post-detail"),
    path("posts/<int:pk>/like/",               PostLikeView.as_view(),          name="post-like"),
    path("posts/<int:pk>/save/",               PostSaveView.as_view(),          name="post-save"),
    path("posts/<int:pk>/report/",             PostReportView.as_view(),        name="post-report"),
    path("posts/<int:pk>/pin/",                PinPostView.as_view(),           name="post-pin"),
    path("posts/<int:post_id>/comments/",      CommentListCreateView.as_view(), name="post-comments"),
    path("comments/<int:pk>/",                 CommentDetailView.as_view(),     name="comment-detail"),
    path("comments/<int:pk>/like/",            CommentLikeView.as_view(),       name="comment-like"),
    path("comments/<int:comment_id>/replies/", CommentRepliesView.as_view(),    name="comment-replies"),
    path("users/<int:user_id>/posts/",         UserPostsView.as_view(),         name="user-posts"),
    path("hashtags/<str:tag>/posts/",          HashtagPostsView.as_view(),      name="hashtag-posts"),
]
