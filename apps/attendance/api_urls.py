from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.attendance import api_views

router = DefaultRouter()
router.register("sessions", api_views.AttendanceSessionViewSet, basename="api-sessions")
router.register("records", api_views.AttendanceRecordViewSet, basename="api-records")

urlpatterns = [path("", include(router.urls))]
