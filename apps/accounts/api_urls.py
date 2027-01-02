from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.accounts import api_views

router = DefaultRouter()
router.register("users", api_views.UserViewSet, basename="api-users")
router.register("audit-logs", api_views.AuditLogViewSet, basename="api-audit-logs")

urlpatterns = [
    path("login/", api_views.LoginAPIView.as_view(), name="api-login"),
    path("logout/", api_views.LogoutAPIView.as_view(), name="api-logout"),
    path("me/", api_views.MeAPIView.as_view(), name="api-me"),
    path("settings/", api_views.SystemSettingAPIView.as_view(), name="api-settings"),
    path("", include(router.urls)),
]
