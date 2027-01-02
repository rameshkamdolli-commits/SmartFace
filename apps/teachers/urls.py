from django.urls import path

from apps.teachers import views

app_name = "teachers"

urlpatterns = [
    path("", views.teacher_list, name="list"),
    path("add/", views.teacher_create, name="create"),
    path("<int:pk>/edit/", views.teacher_edit, name="edit"),
]
