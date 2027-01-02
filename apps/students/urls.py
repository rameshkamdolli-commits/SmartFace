from django.urls import path

from apps.students import views

app_name = "students"

urlpatterns = [
    path("", views.student_list, name="list"),
    path("add/", views.student_create, name="create"),
    path("import/", views.student_import, name="import"),
    path("export/excel/", views.student_export_excel, name="export_excel"),
    path("<int:pk>/", views.student_detail, name="detail"),
    path("<int:pk>/edit/", views.student_edit, name="edit"),
    path("<int:pk>/deactivate/", views.student_deactivate, name="deactivate"),
]
