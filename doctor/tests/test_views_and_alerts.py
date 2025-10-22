# doctor/tests/test_views_and_alerts.py
from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from patient.models import GlucoseLog
from doctor.models import DoctorAlert

User = get_user_model()


class DoctorViewsAndAlertsTests(TestCase):
    def setUp(self):
        self.doc = User.objects.create_user(username="doc", password="x", role="DOCTOR")
        self.pat = User.objects.create_user(
            username="pat", password="x", role="PATIENT", treating_doctor=self.doc
        )

    def test_doctor_home_requires_doctor_role(self):
        # anonymous
        res = self.client.get(reverse("doctor_home"))
        self.assertEqual(res.status_code, 302)
        self.assertIn("/accounts/login", res["Location"])

        # patient logged in -> redirect away
        self.client.login(username="pat", password="x")
        res = self.client.get(reverse("doctor_home"))
        self.assertEqual(res.status_code, 302)

    def test_doctor_home_lists_patients(self):
        self.client.login(username="doc", password="x")
        res = self.client.get(reverse("doctor_home"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "My Patients")
        self.assertContains(res, "pat")

    def test_alerts_feed_and_mark_read(self):
        # create an abnormal reading to trigger alert
        GlucoseLog.objects.create(
            user=self.pat, measured_at=datetime.now(timezone.utc), value_mgdl=300
        )
        self.client.login(username="doc", password="x")
        feed = self.client.get(reverse("doctor_alerts_feed"), HTTP_ACCEPT="application/json")
        self.assertEqual(feed.status_code, 200)
        data = feed.json()
        self.assertIn("alerts", data)
        self.assertTrue(len(data["alerts"]) >= 1)
        alert_id = data["alerts"][0]["id"]

        # mark read
        mark_url = reverse("doctor_alerts_mark_read", args=[alert_id])
        res = self.client.post(mark_url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(DoctorAlert.objects.filter(id=alert_id, is_read=True).exists())

    def test_doctor_patient_detail_security(self):
        self.client.login(username="doc", password="x")
        url = reverse("doctor_patient_detail", args=[self.pat.id])
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        # try to open a patient that isn't mine
        other_doc = User.objects.create_user(username="doc2", password="x", role="DOCTOR")
        other_pat = User.objects.create_user(
            username="pat2", password="x", role="PATIENT", treating_doctor=other_doc
        )
        res2 = self.client.get(reverse("doctor_patient_detail", args=[other_pat.id]))
        self.assertEqual(res2.status_code, 302)  # redirected with error message
