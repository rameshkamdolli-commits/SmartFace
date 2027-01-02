"""Root URL configuration for SmartFace."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("django-admin/", admin.site.urls),
    # Web views
    path("", include("apps.dashboard.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("students/", include("apps.students.urls")),
    path("teachers/", include("apps.teachers.urls")),
    path("academics/", include("apps.academics.urls")),
    path("face/", include("apps.face_recognition.urls")),
    path("attendance/", include("apps.attendance.urls")),
    path("reports/", include("apps.reports.urls")),
    # REST API v1
    path("api/v1/auth/", include("apps.accounts.api_urls")),
    path("api/v1/students/", include("apps.students.api_urls")),
    path("api/v1/teachers/", include("apps.teachers.api_urls")),
    path("api/v1/academics/", include("apps.academics.api_urls")),
    path("api/v1/face/", include("apps.face_recognition.api_urls")),
    path("api/v1/attendance/", include("apps.attendance.api_urls")),
    path("api/v1/reports/", include("apps.reports.api_urls")),
    path("api/v1/dashboard/", include("apps.dashboard.api_urls")),
    # OpenAPI / Swagger Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-swagger"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="api-schema"), name="api-redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
