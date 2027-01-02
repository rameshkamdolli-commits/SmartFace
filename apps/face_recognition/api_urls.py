from django.urls import path

from apps.face_recognition import api_views

urlpatterns = [
    path("status/", api_views.ModelStatusAPIView.as_view(), name="api-face-status"),
    path("enroll/", api_views.FaceEnrollAPIView.as_view(), name="api-face-enroll"),
    path("recognize/", api_views.FaceRecognizeAPIView.as_view(), name="api-face-recognize"),
]
