from django.urls import path

from apps.reports.api_views import AttendanceReportAPIView

urlpatterns = [
    path("summary/", AttendanceReportAPIView.as_view(), name="api-reports-summary"),
]
