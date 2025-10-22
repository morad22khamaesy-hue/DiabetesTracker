# patient/tests/test_views.py
from datetime import datetime, timedelta, timezone

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from patient.models import GlucoseLog

User = get_user_model()


class PatientViewsTests(TestCase):
    def setUp(self):
        self.password = "x"
        self.patient = User.objects.create_user(
            username="pat", password=self.password, role="PATIENT"
        )

    def test_patient_home_requires_login(self):
        url = reverse("patient_home")
        res = self.client.get(url)
        # should redirect to login
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login", res["Location"])

    def test_patient_home_ok_for_patient(self):
        self.client.login(username="pat", password=self.password)
        res = self.client.get(reverse("patient_home"))
        self.assertEqual(res.status_code, 200)
        # תוכן כללי של הדף החינוכי
        self.assertContains(res, "Patient Education")

    def test_patient_glucose_create_log(self):
        self.client.login(username="pat", password=self.password)
        when = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        res = self.client.post(
            reverse("patient_glucose"),
            data={"value_mgdl": 135, "measured_at": when, "note": "after lunch"},
            follow=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(
            GlucoseLog.objects.filter(user=self.patient, value_mgdl=135, note__icontains="lunch").exists()
        )

    def test_patient_glucose_requires_auth(self):
        when = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        res = self.client.post(
            reverse("patient_glucose"),
            data={"value_mgdl": 120, "measured_at": when},
        )
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login", res["Location"])
