from django import forms
from django.utils import timezone

from .models import GlucoseLog


class GlucoseLogForm(forms.ModelForm):
    class Meta:
        model = GlucoseLog
        fields = ["value_mgdl", "measured_at", "note"]
        widgets = {
            "value_mgdl": forms.NumberInput(attrs={
                "min": "20", "max": "800", "step": "0.1",
                "placeholder": "Enter glucose (mg/dL)"
            }),
            "measured_at": forms.DateTimeInput(attrs={
                "type": "datetime-local"
            }),
            "note": forms.TextInput(attrs={"placeholder": "Optional note"})
        }

    def __init__(self, *args, **kwargs):
        # the view will pass the user so we can validate per-user uniqueness by date
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

    def clean_value_mgdl(self):
        v = self.cleaned_data.get("value_mgdl")
        if v is None:
            raise forms.ValidationError("Glucose value is required.")
        if v <= 0 or v > 800:
            raise forms.ValidationError("Value must be between 1 and 800 mg/dL.")
        return v

    def clean_measured_at(self):
        dt = self.cleaned_data.get("measured_at")
        if dt is None:
            raise forms.ValidationError("Measurement date & time is required.")
        # allow up to +5 minutes for client clock drift
        if dt > timezone.now() + timezone.timedelta(minutes=5):
            raise forms.ValidationError("Measurement time cannot be in the far future.")
        return dt

    def clean(self):
        """
        Prevent more than one log per user per day.
        Adds a friendly error on 'measured_at' if a duplicate exists.
        """
        cleaned = super().clean()
        user = self.user
        measured_at = cleaned.get("measured_at")

        if user and measured_at:
            # Normalize to local date (same logic the model uses for measured_date)
            m_date = timezone.localtime(measured_at).date()
            qs = GlucoseLog.objects.filter(user=user, measured_date=m_date)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error("measured_at", "You already submitted a glucose log for this date.")
        return cleaned
