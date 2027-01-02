from django.urls import path

from apps.academics import views

app_name = "academics"

urlpatterns = [
    path("years/", views.academic_year_list, name="year_list"),
    path("years/add/", views.academic_year_create, name="year_create"),
    path("years/<int:pk>/edit/", views.academic_year_edit, name="year_edit"),
    path("classrooms/", views.classroom_list, name="classroom_list"),
    path("classrooms/add/", views.classroom_create, name="classroom_create"),
    path("classrooms/<int:pk>/edit/", views.classroom_edit, name="classroom_edit"),
    path("subjects/", views.subject_list, name="subject_list"),
    path("subjects/add/", views.subject_create, name="subject_create"),
    path("subjects/<int:pk>/edit/", views.subject_edit, name="subject_edit"),
]
