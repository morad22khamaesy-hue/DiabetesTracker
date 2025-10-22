from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class GlucoseLog(models.Model):
    """
    One glucose measurement per day per user.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="glucose_logs",
    )

    value_mgdl = models.DecimalField("Glucose (mg/dL)", max_digits=5, decimal_places=1)
    measured_at = models.DateTimeField(default=timezone.now)

    # נשמר כתאריך לועזי (לפי TIME_ZONE) וננעל ליחודיות פר־משתמש ביום
    measured_date = models.DateField(editable=False, db_index=True)

    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-measured_at"]
        indexes = [
            models.Index(fields=["user", "measured_date"]),
            models.Index(fields=["user", "measured_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "measured_date"],
                name="uniq_glucoselog_user_per_date",
            ),
        ]

    def __str__(self):
        try:
            local_dt = timezone.localtime(self.measured_at)
        except Exception:
            local_dt = self.measured_at
        user_display = getattr(self.user, "username", str(self.user))
        return f"{user_display} - {self.value_mgdl} mg/dL @ {local_dt:%Y-%m-%d %H:%M}"

    def _compute_local_date(self):
        if not self.measured_at:
            return None
        return timezone.localtime(self.measured_at).date()

    def clean(self):
        super().clean()
        if not self.user_id or not self.measured_at:
            return
        self.measured_date = self._compute_local_date()
        if not self.measured_date:
            raise ValidationError({"measured_at": "Invalid measurement time."})
        qs = GlucoseLog.objects.filter(user_id=self.user_id, measured_date=self.measured_date)
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        if qs.exists():
            raise ValidationError({"measured_at": "You already submitted a glucose log for this calendar day."})

    def save(self, *args, **kwargs):
        if self.measured_at:
            self.measured_date = self._compute_local_date()
        super().save(*args, **kwargs)

class ChatMessage(models.Model):
    """
    One thread per doctor<->patient pair; messages are appended chronologically.
    """
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_as_doctor",
    )
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_as_patient",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_messages_sent",
    )
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["doctor", "patient", "created_at"]),
        ]

    def clean(self):
        # sender must be either the doctor or the patient
        if self.sender_id not in (self.doctor_id, self.patient_id):
            raise ValidationError("Sender must be the doctor or the patient of this thread.")

    def __str__(self):
        who = "Dr" if self.sender_id == self.doctor_id else "Pt"
        return f"[{who}] {self.created_at:%Y-%m-%d %H:%M} • {self.body[:30]}..."