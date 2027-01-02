"""
Tests for authentication, login, logout, and custom User role behavior.
"""
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import AuditLog, SystemSetting, User


class AccountsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_t", email="admin@test.edu", password="StrongPassword123!"
        )
        self.student_user = User.objects.create_user(
            username="stu_t", email="stu@test.edu", password="StrongPassword123!", role=User.Role.STUDENT
        )

    def test_login_page_renders(self):
        res = self.client.get(reverse("accounts:login"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "SmartFace")

    def test_valid_login_creates_audit_log(self):
        res = self.client.post(
            reverse("accounts:login"),
            {"username": "admin_t", "password": "StrongPassword123!"},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(AuditLog.objects.filter(actor=self.admin, action=AuditLog.Action.LOGIN).exists())

    def test_invalid_login_rejected(self):
        res = self.client.post(
            reverse("accounts:login"),
            {"username": "admin_t", "password": "WrongPassword!"},
        )
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.wsgi_request.user.is_authenticated)

    def test_api_login_and_me(self):
        res = self.client.post(
            "/api/v1/auth/login/",
            {"username": "admin_t", "password": "StrongPassword123!"},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["success"])
        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["user"]["role"], "ADMIN")

    def test_system_settings_singleton_validation(self):
        cfg = SystemSetting.get_solo()
        self.assertEqual(cfg.pk, 1)
        cfg.cosine_threshold = 0.40
        cfg.save()
        self.assertAlmostEqual(SystemSetting.get_solo().cosine_threshold, 0.40)
