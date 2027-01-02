"""
Tests for attendance sessions, duplicate prevention, percentage formula,
correction audit trail, and Excel/PDF exports.
"""
from datetime import date, time

from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from apps.academics.models import AcademicYear, Classroom, Subject
from apps.accounts.models import AuditLog, User
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.attendance.services import calculate_percentage, get_student_attendance_summary
from apps.students.models import Student
from apps.teachers.models import Teacher


class AttendanceTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_a", email="admin_a@test.edu", password="StrongPassword123!"
        )
        t_user = User.objects.create_user(
            username="teacher_a", email="teacher_a@test.edu", password="StrongPassword123!", role=User.Role.TEACHER
        )
        self.teacher = Teacher.objects.create(
            user=t_user, employee_id="EMP01", full_name="Dr. Anita Rao", email="teacher_a@test.edu", department="BCA"
        )
        self.year = AcademicYear.objects.create(
            name="2026-2027", start_date=date(2026, 6, 1), end_date=date(2027, 5, 31), is_current=True
        )
        self.classroom = Classroom.objects.create(
            name="BCA 6A", code="BCA-6A", department="BCA", semester=6, academic_year=self.year, class_teacher=self.teacher
        )
        self.subject = Subject.objects.create(
            name="Artificial Intelligence", code="BCA601", classroom=self.classroom, teacher=self.teacher
        )
        self.student = Student.objects.create(
            student_id="STU101", full_name="Sneha Joshi", roll_number="01", email="sneha@test.edu",
            classroom=self.classroom, department="BCA", academic_year=self.year
        )
        self.session = AttendanceSession.objects.create(
            classroom=self.classroom, subject=self.subject, academic_year=self.year,
            teacher=self.teacher, session_date=date(2026, 8, 10), start_time=time(9, 0)
        )
        self.client.force_login(self.admin)

    def test_duplicate_attendance_prevented(self):
        AttendanceRecord.objects.create(
            session=self.session, student=self.student, classroom=self.classroom,
            subject=self.subject, attendance_date=self.session.session_date,
            status=AttendanceRecord.Status.PRESENT, marked_by=self.admin
        )
        with self.assertRaises(IntegrityError):
            AttendanceRecord.objects.create(
                session=self.session, student=self.student, classroom=self.classroom,
                subject=self.subject, attendance_date=self.session.session_date,
                status=AttendanceRecord.Status.PRESENT, marked_by=self.admin
            )

    def test_attendance_percentage_formula(self):
        self.assertEqual(calculate_percentage(0, 0), 0.0)
        self.assertEqual(calculate_percentage(3, 4), 75.0)
        self.assertEqual(calculate_percentage(7, 10), 70.0)

        for day_num, status in [(10, "PRESENT"), (11, "PRESENT"), (12, "ABSENT"), (13, "LATE")]:
            sess = AttendanceSession.objects.create(
                classroom=self.classroom, subject=self.subject, academic_year=self.year,
                teacher=self.teacher, session_date=date(2026, 8, day_num), start_time=time(10, 0)
            )
            AttendanceRecord.objects.create(
                session=sess, student=self.student, classroom=self.classroom,
                subject=self.subject, attendance_date=sess.session_date, status=status
            )
        summary = get_student_attendance_summary(self.student)
        self.assertEqual(summary["total"], 4)
        self.assertEqual(summary["effective_present"], 3)
        self.assertEqual(summary["percentage"], 75.0)
        self.assertFalse(summary["low_attendance"])

    def test_correction_writes_audit_log(self):
        rec = AttendanceRecord.objects.create(
            session=self.session, student=self.student, classroom=self.classroom,
            subject=self.subject, attendance_date=self.session.session_date,
            status=AttendanceRecord.Status.ABSENT, marked_by=self.admin
        )
        res = self.client.post(
            reverse("attendance:correct_record", args=[rec.pk]),
            {"status": "PRESENT", "remarks": "Verified student present on camera review"},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        rec.refresh_from_db()
        self.assertEqual(rec.status, "PRESENT")
        self.assertTrue(
            AuditLog.objects.filter(action=AuditLog.Action.ATTENDANCE_UPDATE, target_id=str(rec.pk)).exists()
        )

    def test_report_excel_and_pdf_exports(self):
        AttendanceRecord.objects.create(
            session=self.session, student=self.student, classroom=self.classroom,
            subject=self.subject, attendance_date=self.session.session_date, status="PRESENT"
        )
        xls = self.client.get(reverse("reports:export_excel") + "?start_date=2026-08-01&end_date=2026-08-31")
        self.assertEqual(xls.status_code, 200)
        self.assertIn("spreadsheetml.sheet", xls["Content-Type"])

        pdf = self.client.get(reverse("reports:export_pdf") + "?start_date=2026-08-01&end_date=2026-08-31")
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
