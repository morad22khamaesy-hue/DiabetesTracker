# patient/tests/test_chat_and_alerts.py
from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.test import TestCase

from patient.models import GlucoseLog
from doctor.models import DoctorAlert

User = get_user_model()


class PatientChatAndAlertsTests(TestCase):
    def setUp(self):
        self.doc = User.objects.create_user(username="doc", password="x", role="DOCTOR")
        self.pat = User.objects.create_user(
            username="pat", password="x", role="PATIENT", treating_doctor=self.doc
        )

    def test_high_glucose_creates_alert_for_doctor(self):
        self.client.login(username="pat", password="x")
        GlucoseLog.objects.create(
            user=self.pat, measured_at=datetime.now(timezone.utc), value_mgdl=320, note="stress day"
        )
        # בהנחה שיש signal שיוצר התראה אם הערך לא תקין
        self.assertTrue(
            DoctorAlert.objects.filter(doctor=self.doc, patient=self.pat, is_read=False).exists()
        )

    def test_low_glucose_creates_alert_for_doctor(self):
        self.client.login(username="pat", password="x")
        GlucoseLog.objects.create(
            user=self.pat, measured_at=datetime.now(timezone.utc), value_mgdl=55, note="before lunch"
        )
        self.assertTrue(
            DoctorAlert.objects.filter(doctor=self.doc, patient=self.pat, is_read=False).exists()
        )
