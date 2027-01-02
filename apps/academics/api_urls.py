from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.academics import api_views

router = DefaultRouter()
router.register("years", api_views.AcademicYearViewSet, basename="api-years")
router.register("classrooms", api_views.ClassroomViewSet, basename="api-classrooms")
router.register("subjects", api_views.SubjectViewSet, basename="api-subjects")

urlpatterns = [path("", include(router.urls))]
