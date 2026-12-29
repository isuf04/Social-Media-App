"""Routes for authentication, profiles, password, block."""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    BlockView,
    ChangePasswordView,
    DeleteAccountView,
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
    # Auth
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("auth/change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("auth/delete-account/", DeleteAccountView.as_view(), name="delete-account"),
    # Profiles
    path("users/", UserListView.as_view(), name="user-list"),
    path("users/me/", OwnProfileView.as_view(), name="own-profile"),
    path("users/search/", UserSearchView.as_view(), name="user-search"),
    path("users/<int:pk>/", UserDetailView.as_view(), name="user-detail"),
    # Block
    path("users/<int:user_id>/block/", BlockView.as_view(), name="user-block"),
]
