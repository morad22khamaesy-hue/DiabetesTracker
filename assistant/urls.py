# assistant/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="assistant_home"),
    path("feed/", views.feed, name="assistant_feed"),
    path("send/", views.send, name="assistant_send"),
    path("clear/", views.clear, name="assistant_clear"),
]
