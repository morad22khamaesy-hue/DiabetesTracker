# assistant/admin.py
from django.contrib import admin
from .models import AssistantMessage


@admin.register(AssistantMessage)
class AssistantMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "role", "created_at")
    list_filter = ("role", "created_at")
    search_fields = ("text", "user__username", "user__first_name", "user__last_name")
    ordering = ("-created_at",)
