from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    BlockView, ChangePasswordView, ClearRecentlyViewedView,
    DeleteAccountView, LoginView, LogoutView, MeView, MuteView,
    OwnProfileView, RegisterView, TwoFADisableView, TwoFASetupView,
    UserDetailView, UserListView, UserSearchView,
)

urlpatterns = [
    path("auth/register/",         RegisterView.as_view(),        name="register"),
    path("auth/login/",            LoginView.as_view(),           name="login"),
    path("auth/logout/",           LogoutView.as_view(),          name="logout"),
    path("auth/token/refresh/",    TokenRefreshView.as_view(),    name="token-refresh"),
    path("auth/me/",               MeView.as_view(),              name="me"),
    path("auth/change-password/",  ChangePasswordView.as_view(),  name="change-password"),
    path("auth/delete-account/",   DeleteAccountView.as_view(),   name="delete-account"),
    path("auth/2fa/setup/",        TwoFASetupView.as_view(),      name="2fa-setup"),
    path("auth/2fa/disable/",      TwoFADisableView.as_view(),    name="2fa-disable"),
    path("users/",                 UserListView.as_view(),        name="user-list"),
    path("users/me/",              OwnProfileView.as_view(),      name="own-profile"),
    path("users/search/",          UserSearchView.as_view(),      name="user-search"),
    path("users/<int:pk>/",        UserDetailView.as_view(),      name="user-detail"),
    path("users/<int:user_id>/block/", BlockView.as_view(),       name="user-block"),
    path("users/<int:user_id>/mute/",  MuteView.as_view(),        name="user-mute"),
    path("posts/recently-viewed/clear/", ClearRecentlyViewedView.as_view(), name="clear-recently-viewed"),
]
