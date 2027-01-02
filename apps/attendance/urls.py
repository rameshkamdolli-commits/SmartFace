from django.urls import path

from apps.attendance import views

app_name = "attendance"

urlpatterns = [
    path("", views.session_list, name="session_list"),
    path("sessions/new/", views.session_create, name="session_create"),
    path("sessions/<int:session_id>/live/", views.live_attendance_view, name="live"),
    path("sessions/<int:session_id>/manual/", views.manual_attendance_view, name="manual_mark"),
    path("sessions/<int:session_id>/close/", views.close_session_view, name="close_session"),
    path("records/<int:record_id>/correct/", views.correct_record_view, name="correct_record"),
]
