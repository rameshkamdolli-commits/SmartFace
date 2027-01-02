from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.students import api_views

router = DefaultRouter()
router.register("", api_views.StudentViewSet, basename="api-students")

urlpatterns = [path("", include(router.urls))]
