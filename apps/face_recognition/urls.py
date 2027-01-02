from django.urls import path

from apps.face_recognition import views

app_name = "face_recognition"

urlpatterns = [
    path("", views.registration_hub, name="hub"),
    path("register/<int:student_id>/", views.register_student_face, name="register"),
    path("delete/<int:student_id>/", views.delete_student_biometrics, name="delete"),
]
