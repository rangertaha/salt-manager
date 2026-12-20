from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from core.views import IndexView

urlpatterns = [
    path("", IndexView.as_view(), name="index"),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("admin/", admin.site.urls),
    path("", include("inventory.urls")),
    path("access/", include("access.urls")),
    path("", include("tasks.urls")),
]
