"""Routes for post-related endpoints (extended in the posts module)."""

from django.urls import path

from .views import UserPostsView

urlpatterns = [
    path("users/<int:user_id>/posts/", UserPostsView.as_view(), name="user-posts"),
]
