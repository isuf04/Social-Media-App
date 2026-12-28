"""Routes for authentication and user profile endpoints."""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    LoginView,
    LogoutView,
    MeView,
    OwnProfileView,
    RegisterView,
    UserDetailView,
    UserListView,
    UserSearchView,
)

urlpatterns = [
    # Authentication
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    # Profiles — "me/" and "search/" must be declared before the "<pk>/"
    # route so literal segments are never captured as a numeric primary key.
    path("users/", UserListView.as_view(), name="user-list"),
    path("users/me/", OwnProfileView.as_view(), name="own-profile"),
    path("users/search/", UserSearchView.as_view(), name="user-search"),
    path("users/<int:pk>/", UserDetailView.as_view(), name="user-detail"),
]
