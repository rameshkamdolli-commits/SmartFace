"""
Tests for embedding serialization, optional Fernet encryption, cosine similarity,
unknown face rejection, and enrollment consent validation.
"""
from datetime import date

import numpy as np
from cryptography.fernet import Fernet
from django.test import TestCase, override_settings

from apps.academics.models import AcademicYear, Classroom
from apps.accounts.models import User
from apps.face_recognition.engine import (
    cosine_similarity,
    deserialize_embedding,
    find_best_match,
    serialize_embedding,
)
from apps.students.models import Student


class FaceMatchingTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_f", email="admin_f@test.edu", password="StrongPassword123!"
        )
        self.year = AcademicYear.objects.create(
            name="2026-2027", start_date=date(2026, 6, 1), end_date=date(2027, 5, 31), is_current=True
        )
        self.classroom = Classroom.objects.create(
            name="BCA 6A", code="BCA-6A", department="BCA", semester=6, academic_year=self.year
        )
        self.student = Student.objects.create(
            student_id="STU900", full_name="Vikram Rao", roll_number="01", email="vikram@test.edu",
            classroom=self.classroom, department="BCA", academic_year=self.year
        )
        self.client.force_login(self.admin)

    def test_cosine_similarity_and_best_match(self):
        rng = np.random.default_rng(42)
        emb_a = rng.normal(size=128).astype(np.float32)
        emb_b = rng.normal(size=128).astype(np.float32)
        # Slightly noisy version of emb_a
        emb_a_noisy = emb_a + rng.normal(scale=0.1, size=128).astype(np.float32)

        self.assertGreater(cosine_similarity(emb_a, emb_a_noisy), 0.90)
        self.assertLess(abs(cosine_similarity(emb_a, emb_b)), 0.35)

        candidates = [(1, emb_a), (2, emb_b)]
        matched_id, score = find_best_match(emb_a_noisy, candidates, threshold=0.363)
        self.assertEqual(matched_id, 1)
        self.assertGreaterEqual(score, 0.363)

        # Orthogonal unknown vector must be rejected
        unknown = rng.normal(size=128).astype(np.float32)
        u_id, _ = find_best_match(unknown, candidates, threshold=0.80)
        self.assertIsNone(u_id)

    def test_plain_embedding_roundtrip(self):
        rng = np.random.default_rng(7)
        vec = rng.normal(size=128).astype(np.float32)
        blob, is_enc = serialize_embedding(vec)
        self.assertFalse(is_enc)
        restored = deserialize_embedding(blob, is_encrypted=False)
        self.assertGreater(cosine_similarity(vec, restored), 0.9999)

    def test_fernet_encrypted_embedding_roundtrip(self):
        key = Fernet.generate_key().decode()
        with override_settings(SMARTFACE_BIOMETRIC_ENCRYPTION_KEY=key):
            rng = np.random.default_rng(99)
            vec = rng.normal(size=128).astype(np.float32)
            blob, is_enc = serialize_embedding(vec)
            self.assertTrue(is_enc)
            restored = deserialize_embedding(blob, is_encrypted=True)
            self.assertGreater(cosine_similarity(vec, restored), 0.9999)

    def test_enroll_requires_explicit_consent(self):
        res = self.client.post(
            "/api/v1/face/enroll/",
            {"student_id": self.student.pk, "image": "data:image/jpeg;base64,AAAA", "consent": False},
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["code"], "CONSENT_REQUIRED")
