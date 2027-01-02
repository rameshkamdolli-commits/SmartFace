"""
Tests for role-based access control: teacher isolation & student privacy.
"""
from datetime import date, time

from django.test import TestCase
from django.urls import reverse

from apps.academics.models import AcademicYear, Classroom, Subject
from apps.accounts.models import User
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.students.models import Student
from apps.teachers.models import Teacher


class PermissionTests(TestCase):
    def setUp(self):
        self.year = AcademicYear.objects.create(
            name="2026-2027", start_date=date(2026, 6, 1), end_date=date(2027, 5, 31), is_current=True
        )
        self.t1_user = User.objects.create_user(
            username="teacher1", email="t1@test.edu", password="StrongPassword123!", role=User.Role.TEACHER
        )
        self.t1 = Teacher.objects.create(
            user=self.t1_user, employee_id="T01", full_name="Teacher One", email="t1@test.edu", department="BCA"
        )
        self.cls1 = Classroom.objects.create(
            name="Class 1", code="C1", department="BCA", semester=1, academic_year=self.year, class_teacher=self.t1
        )
        self.cls2 = Classroom.objects.create(
            name="Class 2", code="C2", department="BBA", semester=1, academic_year=self.year
        )
        self.sub1 = Subject.objects.create(name="Sub 1", code="S1", classroom=self.cls1, teacher=self.t1)
        self.sub2 = Subject.objects.create(name="Sub 2", code="S2", classroom=self.cls2)

        self.s1_user = User.objects.create_user(
            username="stu1", email="s1@test.edu", password="StrongPassword123!", role=User.Role.STUDENT
        )
        self.s1 = Student.objects.create(
            user=self.s1_user, student_id="S001", full_name="Student One", roll_number="01",
            email="s1@test.edu", classroom=self.cls1, department="BCA", academic_year=self.year
        )
        self.s2_user = User.objects.create_user(
            username="stu2", email="s2@test.edu", password="StrongPassword123!", role=User.Role.STUDENT
        )
        self.s2 = Student.objects.create(
            user=self.s2_user, student_id="S002", full_name="Student Two", roll_number="01",
            email="s2@test.edu", classroom=self.cls2, department="BBA", academic_year=self.year
        )

        sess1 = AttendanceSession.objects.create(
            classroom=self.cls1, subject=self.sub1, academic_year=self.year, session_date=date(2026, 8, 1), start_time=time(9, 0)
        )
        sess2 = AttendanceSession.objects.create(
            classroom=self.cls2, subject=self.sub2, academic_year=self.year, session_date=date(2026, 8, 1), start_time=time(9, 0)
        )
        AttendanceRecord.objects.create(
            session=sess1, student=self.s1, classroom=self.cls1, subject=self.sub1, attendance_date=date(2026, 8, 1), status="PRESENT"
        )
        AttendanceRecord.objects.create(
            session=sess2, student=self.s2, classroom=self.cls2, subject=self.sub2, attendance_date=date(2026, 8, 1), status="ABSENT"
        )

    def test_teacher_cannot_access_admin_settings(self):
        self.client.force_login(self.t1_user)
        res = self.client.get(reverse("accounts:settings"))
        self.assertEqual(res.status_code, 302)  # redirected away

        api_res = self.client.get("/api/v1/auth/settings/")
        self.assertEqual(api_res.status_code, 403)

    def test_teacher_cannot_view_unrelated_class_students_api(self):
        self.client.force_login(self.t1_user)
        res = self.client.get("/api/v1/students/")
        self.assertEqual(res.status_code, 200)
        ids = [item["student_id"] for item in res.json()["results"]]
        self.assertIn("S001", ids)
        self.assertNotIn("S002", ids)

    def test_student_privacy_only_sees_own_records_api(self):
        self.client.force_login(self.s1_user)
        res = self.client.get("/api/v1/attendance/records/")
        self.assertEqual(res.status_code, 200)
        ids = [item["student_id_code"] for item in res.json()["results"]]
        self.assertEqual(ids, ["S001"])

        # Student cannot hit face enrollment or student admin endpoints
        self.assertEqual(self.client.get("/api/v1/students/").status_code, 403)
        self.assertEqual(self.client.post("/api/v1/face/recognize/", {}).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/dashboard/admin/charts/").status_code, 403)
