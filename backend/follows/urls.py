"""Routes for follow endpoints."""

from django.urls import path

from .views import FollowersListView, FollowToggleView, FollowingListView

urlpatterns = [
    path(
        "users/<int:user_id>/follow/",
        FollowToggleView.as_view(),
        name="follow-toggle",
    ),
    path(
        "users/<int:user_id>/followers/",
        FollowersListView.as_view(),
        name="user-followers",
    ),
    path(
        "users/<int:user_id>/following/",
        FollowingListView.as_view(),
        name="user-following",
    ),
]
