from django.urls import path

from apps.dashboard import api_views

urlpatterns = [
    path("admin/charts/", api_views.AdminChartsAPIView.as_view(), name="api-admin-charts"),
    path("student/charts/", api_views.StudentChartsAPIView.as_view(), name="api-student-charts"),
]
