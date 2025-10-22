# accounts/tests/test_models.py
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class UserModelTests(TestCase):
    def test_user_str_and_roles(self):
        u = User.objects.create_user(
            username="pat1", password="x", role="PATIENT", first_name="Pat", last_name=" Cohen"
        )
        d = User.objects.create_user(
            username="doc1", password="x", role="DOCTOR", first_name="Doc", last_name=" Levi"
        )
        self.assertIn("pat1", str(u))
        self.assertIn("doc1", str(d))
        self.assertEqual(u.role, "PATIENT")
        self.assertEqual(d.role, "DOCTOR")

    def test_treating_doctor_relation(self):
        doc = User.objects.create_user(username="doc", password="x", role="DOCTOR")
        pat = User.objects.create_user(
            username="pat", password="x", role="PATIENT", treating_doctor=doc
        )
        self.assertEqual(pat.treating_doctor, doc)
        # reverse accessor (patients) should contain patient
        self.assertIn(pat, doc.patients.all())

    def test_health_fund_field_optional(self):
        u = User.objects.create_user(username="user", password="x", role="PATIENT")
        self.assertTrue(hasattr(u, "health_fund"))
        self.assertIsNone(u.health_fund)

    def test_date_of_birth_saved_and_age_reasonable(self):
        # We don't calculate age in the model, but we ensure DOB persists
        dob = date.today() - timedelta(days=30 * 365)
        u = User.objects.create_user(username="x", password="x", role="PATIENT", date_of_birth=dob)
        self.assertEqual(u.date_of_birth, dob)
