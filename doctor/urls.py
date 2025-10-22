# doctor/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Doctor home
    path("", views.doctor_home, name="doctor_home"),

    # Patient detail + chat (doctor side)
    path("patient/<int:user_id>/", views.doctor_patient_detail, name="doctor_patient_detail"),
    path("patient/<int:user_id>/chat/feed/", views.doctor_chat_feed, name="doctor_chat_feed"),
    path("patient/<int:user_id>/chat/post/", views.doctor_chat_post, name="doctor_chat_post"),

    # Alerts feed + mark-as-read (doctor side)
    path("alerts/feed/", views.doctor_alerts_feed, name="doctor_alerts_feed"),

    # שני שמות לאותה פונקציה – כדי לכסות גם את השם שהיה בקוד הקודם
    path("alerts/<int:alert_id>/read/", views.doctor_alerts_mark_read, name="doctor_alert_mark_read"),
    path("alerts/<int:alert_id>/mark-read/", views.doctor_alerts_mark_read, name="doctor_alerts_mark_read"),
]
