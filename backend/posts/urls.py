"""Routes for post endpoints."""

from django.urls import path

from .views import PostDetailView, PostListCreateView, UserPostsView

urlpatterns = [
    path("posts/", PostListCreateView.as_view(), name="post-list-create"),
    path("posts/<int:pk>/", PostDetailView.as_view(), name="post-detail"),
    path("users/<int:user_id>/posts/", UserPostsView.as_view(), name="user-posts"),
]
