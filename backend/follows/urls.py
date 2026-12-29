from django.urls import path
from .views import (
    FollowToggleView, FollowRequestListView, FollowRequestActionView,
    FollowersListView, FollowingListView, UserSuggestionsView,
)

urlpatterns = [
    path("users/<int:user_id>/follow/",   FollowToggleView.as_view(),       name="follow-toggle"),
    path("users/<int:user_id>/followers/", FollowersListView.as_view(),      name="user-followers"),
    path("users/<int:user_id>/following/", FollowingListView.as_view(),      name="user-following"),
    path("users/suggestions/",             UserSuggestionsView.as_view(),    name="user-suggestions"),
    path("follow-requests/",               FollowRequestListView.as_view(),  name="follow-requests"),
    path("follow-requests/<int:request_id>/<str:action>/",
         FollowRequestActionView.as_view(), name="follow-request-action"),
]
