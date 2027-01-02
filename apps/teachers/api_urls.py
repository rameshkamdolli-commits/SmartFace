from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.teachers import api_views

router = DefaultRouter()
router.register("", api_views.TeacherViewSet, basename="api-teachers")

urlpatterns = [path("", include(router.urls))]
