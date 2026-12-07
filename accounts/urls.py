from django.urls import path

from . import api_views
from .views import (
    register,
    login_view,
    logout_view,
    profile_view,
    profile_edit,
    ChangePasswordView,
)

app_name = "accounts"

urlpatterns = [
    # Website routes
    path("register/", register, name="register"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("profile/", profile_view, name="profile"),
    path("profile/edit/", profile_edit, name="profile_edit"),
    path("password/change/", ChangePasswordView.as_view(), name="password_change"),

    # API routes
    path("api/register/", api_views.api_register, name="api_register"),
    path("api/login/", api_views.api_login, name="api_login"),
    path("api/logout/", api_views.api_logout, name="api_logout"),
    path("api/me/", api_views.api_me, name="api_me"),
    path(
        "api/change-password/",
        api_views.api_change_password,
        name="api_change_password",
    ),
]
