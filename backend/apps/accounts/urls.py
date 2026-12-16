from django.urls import path

from .views import (
    PasswordChangeViewForUser,
    account_home,
    login_view,
    logout_view,
    password_change_done,
)


app_name = "accounts"

urlpatterns = [
    path("", account_home, name="home"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("password/change/", PasswordChangeViewForUser.as_view(), name="password-change"),
    path("password/change/done/", password_change_done, name="password-change-done"),
]
