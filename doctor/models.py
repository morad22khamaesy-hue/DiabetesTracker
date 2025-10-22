# doctor/models.py
from django.conf import settings
from django.db import models
from patient.models import GlucoseLog

class DoctorAlert(models.Model):
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doctor_alerts",
    )
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="patient_alerts",
    )
    log = models.ForeignKey(
        GlucoseLog,
        on_delete=models.CASCADE,
        related_name="alerts",
    )
    reason = models.CharField(max_length=120, default="Abnormal glucose")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["doctor", "is_read", "created_at"]),
        ]
        unique_together = [("doctor", "log")]  # לאותה בדיקה לא יווצרו כפילויות לרופא

    def __str__(self):
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {self.patient} → {self.doctor} ({self.reason})"
