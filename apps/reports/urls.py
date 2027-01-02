from django.urls import path

from apps.reports import views

app_name = "reports"

urlpatterns = [
    path("", views.report_index, name="index"),
    path("export/excel/", views.report_export_excel_view, name="export_excel"),
    path("export/pdf/", views.report_export_pdf_view, name="export_pdf"),
    path("my-report/<str:fmt>/", views.my_attendance_export, name="my_export"),
]
