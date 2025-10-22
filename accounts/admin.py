from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'email', 'national_id', 'date_of_birth')}),
        ('Role & Health', {'fields': ('role', 'health_fund', 'treating_doctor')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important Dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'password1', 'password2', 'role', 'health_fund', 'email'),
        }),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'health_fund', 'date_of_birth')
    list_filter = ('role', 'health_fund', 'is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'national_id')
    ordering = ('id',)
