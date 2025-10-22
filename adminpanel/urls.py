from django.urls import path
from . import views

urlpatterns = [
    path('gate/', views.adminpanel_gate, name='adminpanel_gate'),
    path('logout/', views.adminpanel_logout, name='adminpanel_logout'),
    path('', views.adminpanel_hub, name='adminpanel_hub'),

    path('users/', views.manage_users, name='adminpanel_manage_users'),
    path('users/delete/<int:pk>/', views.delete_user, name='adminpanel_delete_user'),

    path('doctors/', views.manage_doctors, name='adminpanel_manage_doctors'),
    path('funds/', views.manage_funds, name='adminpanel_manage_funds'),
    path('funds-doctors-patients/', views.funds_doctors_patients, name='adminpanel_funds_doctors_patients'),

    path('hipaa/', views.hipaa_audit, name='adminpanel_hipaa'),
]
