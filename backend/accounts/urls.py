
"""
URL routes for GWANI POINT account endpoints.
"""

from django.urls import path

from accounts.views import (
    csrf_token_view,
    CurrentUserView,
    RegistrationView,
    LoginView,
    RefreshTokenView,
    LogoutView,
)


app_name = "accounts"


urlpatterns = [
    path(
        "csrf/",
        csrf_token_view,
        name="csrf-token",
    ),
    path(
        "me/",
        CurrentUserView.as_view(),
        name="current-user",
    ),
    path(
        "register/",
        RegistrationView.as_view(),
        name="register",
    ),
    path(
        "login/",
        LoginView.as_view(),
        name="login",
    ),
    path(
        "refresh/",
        RefreshTokenView.as_view(),
        name="refresh",
    ),
    path(
        "logout/",
        LogoutView.as_view(),
        name="logout",
    ),
]
