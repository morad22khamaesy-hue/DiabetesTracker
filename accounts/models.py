from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator

class HealthFund(models.TextChoices):
    CLALIT = 'CLALIT', 'Clalit'
    MACCABI = 'MACCABI', 'Maccabi'
    MEUHEDET = 'MEUHEDET', 'Meuhedet'
    LEUMIT = 'LEUMIT', 'Leumit'

class Role(models.TextChoices):
    DOCTOR = 'DOCTOR', 'Doctor'
    PATIENT = 'PATIENT', 'Patient'

# Exactly 9 digits
national_id_validator = RegexValidator(r'^\d{9}$', 'National ID must be exactly 9 digits.')

class User(AbstractUser):
    # נשאיר שמות כרגיל, את הוולידציות הקשוחות נעשה בטפסים (וגם כאן לת"ז)
    national_id = models.CharField('National ID', max_length=9, validators=[national_id_validator], blank=True)
    role = models.CharField('Role', max_length=10, choices=Role.choices)
    health_fund = models.CharField('Health Fund', max_length=20, choices=HealthFund.choices, blank=True)

    treating_doctor = models.ForeignKey(
        'self',
        verbose_name='Treating Doctor',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='patients',
        limit_choices_to={'role': Role.DOCTOR}
    )

    date_of_birth = models.DateField('Date of Birth', null=True, blank=True)

    # 🔥 תמונת פרופיל
    profile_image = models.ImageField(upload_to='profiles/', null=True, blank=True)

    def is_doctor(self):
        return self.role == Role.DOCTOR

    def is_patient(self):
        return self.role == Role.PATIENT

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
