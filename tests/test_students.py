"""
Tests for Student CRUD, duplicate prevention, and StudentEnrollment syncing.
"""
from datetime import date

from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from apps.academics.models import AcademicYear, Classroom
from apps.accounts.models import User
from apps.students.models import Student, StudentEnrollment


class StudentTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_s", email="admin_s@test.edu", password="StrongPassword123!"
        )
        self.year = AcademicYear.objects.create(
            name="2026-2027", start_date=date(2026, 6, 1), end_date=date(2027, 5, 31), is_current=True
        )
        self.classroom = Classroom.objects.create(
            name="BCA Sem 6 - A",
            code="BCA-6A",
            department="Computer Applications",
            semester=6,
            section="A",
            academic_year=self.year,
        )
        self.client.force_login(self.admin)

    def test_create_student_syncs_enrollment(self):
        student = Student.objects.create(
            student_id="STU001",
            full_name="Aarav Sharma",
            roll_number="01",
            email="aarav@test.edu",
            classroom=self.classroom,
            department="Computer Applications",
            academic_year=self.year,
        )
        self.assertTrue(
            StudentEnrollment.objects.filter(
                student=student, classroom=self.classroom, roll_number="01"
            ).exists()
        )

    def test_duplicate_roll_number_blocked(self):
        Student.objects.create(
            student_id="STU001",
            full_name="Aarav Sharma",
            roll_number="01",
            email="aarav@test.edu",
            classroom=self.classroom,
            department="Computer Applications",
            academic_year=self.year,
        )
        with self.assertRaises(IntegrityError):
            Student.objects.create(
                student_id="STU002",
                full_name="Diya Nair",
                roll_number="01",
                email="diya@test.edu",
                classroom=self.classroom,
                department="Computer Applications",
                academic_year=self.year,
            )

    def test_student_excel_export(self):
        Student.objects.create(
            student_id="STU003",
            full_name="Rohan Verma",
            roll_number="03",
            email="rohan@test.edu",
            classroom=self.classroom,
            department="Computer Applications",
            academic_year=self.year,
        )
        res = self.client.get(reverse("students:export_excel"))
        self.assertEqual(res.status_code, 200)
        self.assertIn(
            "spreadsheetml.sheet",
            res["Content-Type"],
        )

    def test_student_api_validation_blocks_duplicate_roll(self):
        Student.objects.create(
            student_id="STU010",
            full_name="Meera Iyer",
            roll_number="10",
            email="meera@test.edu",
            classroom=self.classroom,
            department="Computer Applications",
            academic_year=self.year,
        )
        res = self.client.post(
            "/api/v1/students/",
            {
                "student_id": "STU011",
                "full_name": "Karan Patel",
                "roll_number": "10",
                "email": "karan@test.edu",
                "classroom": self.classroom.pk,
                "department": "Computer Applications",
                "academic_year": self.year.pk,
            },
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.json()["success"])
