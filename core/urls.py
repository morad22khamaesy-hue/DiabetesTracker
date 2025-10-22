# core/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

# דפי בסיס שכבר קיימים אצלך
from accounts.views import (
    home_view,
    favicon_view,
)

urlpatterns = [
    path("", home_view, name="home"),
    path("favicon.ico", favicon_view, name="favicon"),

    # אפליקציות
    path("accounts/", include("accounts.urls")),
    path("adminpanel/", include("adminpanel.urls")),
    path("", include("patient.urls")),  # <<< מוסיף את נתיבי המטופל
    path("django-admin/", admin.site.urls),
    path("doctor/", include("doctor.urls")),
    path("assistant/", include("assistant.urls")),
]

# קבצי מדיה סטטיים לפיתוח
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
