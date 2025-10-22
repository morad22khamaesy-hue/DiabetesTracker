from django.urls import path
from . import views

urlpatterns = [
    # דף בית למטופל
    path("patient/", views.patient_home, name="patient_home"),
    # אליאס כדי שתבניות שמפנות ל־patient_education יעבדו
    path("patient/education/", views.patient_home, name="patient_education"),

    # בדיקות סוכר
    path("patient/glucose/", views.patient_glucose, name="patient_glucose"),

    # תוכניות תזונה מפורטות (3 הדפים)
    path("patient/nutrition/mediterranean/", views.nutrition_med, name="nutrition_med"),
    path("patient/nutrition/lowcarb/", views.nutrition_lowcarb, name="nutrition_lowcarb"),
    path("patient/nutrition/dash/", views.nutrition_dash, name="nutrition_dash"),

    # ---- Chat (patient side) ----
    path("patient/chat/", views.patient_chat, name="patient_chat"),
    path("patient/chat/feed/", views.patient_chat_feed, name="patient_chat_feed"),
    path("patient/chat/post/", views.patient_chat_post, name="patient_chat_post"),
]
