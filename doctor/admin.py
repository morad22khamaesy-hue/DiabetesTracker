# doctor/admin.py
from django.contrib import admin
from .models import DoctorAlert

@admin.register(DoctorAlert)
class DoctorAlertAdmin(admin.ModelAdmin):
    list_display = ("id", "doctor", "patient", "reason", "is_read", "created_at")
    list_filter = ("is_read", "doctor")
    search_fields = ("patient__username", "doctor__username", "reason")
    ordering = ("-created_at",)
