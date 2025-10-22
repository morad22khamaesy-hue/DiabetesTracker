from django.db import models

class AuditLog(models.Model):
    # מתי בוצעה הפעולה
    timestamp = models.DateTimeField(auto_now_add=True)

    # מזהה משתמש (לא FK כדי שיהיה עמיד גם אם המשתמש יימחק)
    user_id = models.IntegerField(null=True, blank=True)
    username = models.CharField(max_length=150, null=True, blank=True)
    user_role = models.CharField(max_length=20, null=True, blank=True)  # ADMIN/DOCTOR/PATIENT/None

    # פרטי הבקשה
    method = models.CharField(max_length=10)  # GET/POST/PUT/PATCH/DELETE
    path = models.CharField(max_length=2048)
    query_string = models.TextField(blank=True, default="")
    body_json = models.TextField(blank=True, default="")
    ip = models.CharField(max_length=64, blank=True, default="")
    user_agent = models.TextField(blank=True, default="")

    # תוצאת הבקשה
    status_code = models.IntegerField()
    duration_ms = models.IntegerField(default=0)

    # תיאור פעולה לוגי + אובייקט (אם יש)
    action = models.CharField(max_length=64, blank=True, default="")  # READ/CREATE/UPDATE/DELETE/EXPORT/LOGIN/LOGOUT/ADMIN
    object_type = models.CharField(max_length=64, blank=True, default="")
    object_id = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["-timestamp"]),
            models.Index(fields=["method"]),
            models.Index(fields=["status_code"]),
            models.Index(fields=["user_id"]),
            models.Index(fields=["username"]),
            models.Index(fields=["action"]),
        ]

    def __str__(self):
        return f"{self.timestamp} {self.method} {self.path} {self.status_code} {self.username or '-'}"
